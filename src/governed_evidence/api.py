import mimetypes
from contextlib import asynccontextmanager
from typing import Annotated, Any
from urllib.parse import quote

import boto3
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from governed_evidence.auth import (
    ADMIN,
    ADMIN_CONTEXT_HEADER,
    APPROVE_REPORT,
    GENERATE_REPORT,
    INVESTIGATE,
    MANAGE_WORKSPACE,
    RUN_ASSESSMENT,
    UPLOAD_EVIDENCE,
    VIEW_AUDIT,
    VIEW_EVIDENCE,
    AuthenticatedIdentity,
    Principal,
    assert_tenant,
    authenticated_identity,
    current_principal,
    decode_admin_context,
    issue_admin_context,
    require,
)
from governed_evidence.config import get_settings
from governed_evidence.database import SessionLocal, create_schema, get_db
from governed_evidence.models import (
    AnalysisResponse,
    Approval,
    AssessmentResult,
    AssessmentRun,
    AuditEvent,
    Baseline,
    Claim,
    EnvironmentGeneration,
    Finding,
    FindingEvent,
    Job,
    ParseArtifact,
    ProposedFinding,
    ReportVersion,
    Source,
    SourceRevision,
    TemplateVersion,
    Tenant,
    Workspace,
)
from governed_evidence.parsing import resolve_locator
from governed_evidence.projections import (
    ProjectionUnavailable,
    graph_neighbourhood,
    projection_health,
    rebuild_projection,
    semantic_search,
)
from governed_evidence.read_models import (
    homepage,
    principal_summary,
    source_summary,
    visible_investigation_summaries,
    visible_report_summaries,
    visible_workspace_summaries,
    workspace_summary,
)
from governed_evidence.schemas import (
    AdminContextCreate,
    AnalysisOut,
    ApprovalCreate,
    AssessmentRunOut,
    BaselineCreate,
    BaselineOut,
    EnvironmentResetCreate,
    FindingTransition,
    InvestigationCreate,
    JobOut,
    ProjectionRebuildCreate,
    ReportCreate,
    ReportOut,
    SourceOut,
    TenantOut,
    UploadOut,
    WorkspaceCreate,
    WorkspaceOut,
)
from governed_evidence.services import (
    EvidenceAccessDenied,
    IdempotencyConflict,
    archive_and_reset_environment,
    audit,
    correlation_id,
    create_baseline,
    create_ingestion,
    create_report,
    enqueue_job,
    investigate,
    make_evidence_pack,
    seed,
    visible_sources,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_schema()
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(
    title="Governed Evidence API",
    version="1.0.0",
    description="MOCK DATA / NON-PRODUCTION governed-evidence POC",
    lifespan=lifespan,
)
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):
    request.state.correlation_id = request.headers.get("X-Correlation-ID", correlation_id())
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = request.state.correlation_id
    return response


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": f"http_{exc.status_code}",
                "message": str(exc.detail),
                "correlation_id": getattr(request.state, "correlation_id", "unavailable"),
            }
        },
    )


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Resource not found")


def _serialize(model: Any) -> dict[str, Any]:
    return {column.name: getattr(model, column.name) for column in model.__table__.columns}


def _assert_workspace_membership(workspace: Workspace, principal: Principal) -> None:
    assert_tenant(workspace.tenant_id, principal)
    if workspace.member_user_ids and principal.user_id not in workspace.member_user_ids:
        raise _not_found()


@app.get("/healthz")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
def ready(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(select(1))
    return {"status": "ready"}


@app.get("/api/v1/bootstrap")
def bootstrap(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> dict[str, Any]:
    tenant = db.get(Tenant, principal.tenant_id)
    if not tenant:
        raise _not_found()
    generation_id = db.scalar(
        select(EnvironmentGeneration.id)
        .where(EnvironmentGeneration.status == "active")
        .order_by(EnvironmentGeneration.created_at.desc())
    )
    return {
        "classification": tenant.classification,
        "tenant": TenantOut.model_validate(tenant),
        "principal": principal_summary(db, principal),
        "navigation": ["Home", "Evidence", "Workspaces", "Reviews", "Investigations", "Reports"],
        "environment_generation_id": generation_id,
        "homepage": homepage(db, principal),
    }


@app.get("/api/v1/homepage")
def get_homepage(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> dict[str, Any]:
    return homepage(db, principal)


def _require_global_admin(identity: AuthenticatedIdentity) -> None:
    if not identity.is_global_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Signed global ADMIN claim required")


def _admin_context_audit(
    db: Session,
    request: Request,
    identity: AuthenticatedIdentity,
    tenant_id: str,
    action: str,
    context_id: str | None,
    reason: str | None,
    extra: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditEvent(
            tenant_id=tenant_id,
            actor_id=identity.user_id,
            action=action,
            resource_type="tenant",
            resource_id=tenant_id,
            correlation_id=request.state.correlation_id,
            context={
                "global_admin": True,
                "context_id": context_id,
                "reason": reason,
                "target_tenant_id": tenant_id,
                **(extra or {}),
            },
        )
    )


@app.get("/api/v1/admin/contexts/tenants", response_model=list[TenantOut])
def global_admin_tenants(
    request: Request,
    identity: AuthenticatedIdentity = Depends(authenticated_identity),
    db: Session = Depends(get_db),
) -> list[Tenant]:
    _require_global_admin(identity)
    tenants = list(db.scalars(select(Tenant).order_by(Tenant.name)))
    for tenant in tenants:
        _admin_context_audit(db, request, identity, tenant.id, "admin.tenants.read", None, "Select tenant context")
    db.commit()
    return tenants


@app.post("/api/v1/admin/contexts", status_code=status.HTTP_201_CREATED)
def enter_global_admin_context(
    payload: AdminContextCreate,
    request: Request,
    identity: AuthenticatedIdentity = Depends(authenticated_identity),
    x_admin_context: str | None = Header(default=None, alias=ADMIN_CONTEXT_HEADER),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _require_global_admin(identity)
    tenant = db.get(Tenant, payload.tenant_id)
    if not tenant:
        raise _not_found()
    previous: dict[str, object] | None = None
    if x_admin_context:
        previous = decode_admin_context(x_admin_context, identity, db)
        _admin_context_audit(
            db,
            request,
            identity,
            str(previous["tenant_id"]),
            "admin.context.switch",
            str(previous["jti"]),
            str(previous["reason"]),
            {"new_target_tenant_id": tenant.id, "new_reason": payload.reason.strip()},
        )
    token, context_id, expires_at = issue_admin_context(identity, tenant.id, payload.reason.strip())
    _admin_context_audit(
        db,
        request,
        identity,
        tenant.id,
        "admin.context.enter",
        context_id,
        payload.reason.strip(),
        {"previous_context_id": str(previous["jti"]) if previous else None},
    )
    db.commit()
    return {
        "context_token": token,
        "context_id": context_id,
        "tenant": TenantOut.model_validate(tenant),
        "reason": payload.reason.strip(),
        "expires_at": expires_at,
        "classification": "MOCK DATA / NON-PRODUCTION",
    }


@app.post("/api/v1/admin/contexts/exit", status_code=status.HTTP_204_NO_CONTENT)
def exit_global_admin_context(
    request: Request,
    identity: AuthenticatedIdentity = Depends(authenticated_identity),
    x_admin_context: str = Header(alias=ADMIN_CONTEXT_HEADER),
    db: Session = Depends(get_db),
) -> Response:
    _require_global_admin(identity)
    context = decode_admin_context(x_admin_context, identity, db)
    _admin_context_audit(
        db,
        request,
        identity,
        str(context["tenant_id"]),
        "admin.context.exit",
        str(context["jti"]),
        str(context["reason"]),
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/v1/tenants", response_model=list[TenantOut])
def tenants(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> list[Tenant]:
    tenant = db.get(Tenant, principal.tenant_id)
    return [tenant] if tenant else []


@app.post("/api/v1/admin/seed")
def seed_environment(_: Principal = Depends(require(ADMIN)), db: Session = Depends(get_db)) -> dict[str, Any]:
    return seed(db)


@app.post("/api/v1/admin/environment-reset", response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
def reset_environment(
    payload: EnvironmentResetCreate,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    principal: Principal = Depends(require(ADMIN)),
    db: Session = Depends(get_db),
) -> Job:
    if payload.confirmation != "RESET MOCK ENVIRONMENT":
        raise HTTPException(status.HTTP_412_PRECONDITION_FAILED, "Explicit reset confirmation is required")
    if not idempotency_key:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "Idempotency-Key is required")
    existing = db.scalar(
        select(Job).where(
            Job.tenant_id == principal.tenant_id,
            Job.kind == "environment_reset",
            Job.idempotency_key == idempotency_key,
        )
    )
    if existing:
        return existing
    active_reset = db.scalar(select(Job.id).where(Job.kind == "environment_reset", Job.status == "running"))
    if active_reset:
        raise HTTPException(status.HTTP_409_CONFLICT, "An environment reset is already running")
    job = Job(
        tenant_id=principal.tenant_id,
        kind="environment_reset",
        payload={"confirmation": payload.confirmation},
        idempotency_key=idempotency_key,
        correlation_id=request.state.correlation_id,
    )
    db.add(job)
    db.flush()
    db.commit()
    db.refresh(job)
    try:
        archive_and_reset_environment(db, principal, job, request.state.correlation_id)
    except Exception as exc:
        db.rollback()
        persisted = db.get(Job, job.id)
        if persisted:
            persisted.status = "failed"
            persisted.error = type(exc).__name__
            db.commit()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Environment reset failed safely") from exc
    db.refresh(job)
    return job


@app.post("/api/v1/admin/projections/reconcile", response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
def reconcile_projections(
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    principal: Principal = Depends(require(ADMIN)),
    db: Session = Depends(get_db),
) -> Job:
    if not idempotency_key:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "Idempotency-Key is required")
    existing = db.scalar(
        select(Job).where(
            Job.tenant_id == principal.tenant_id,
            Job.kind == "projection_reconcile",
            Job.idempotency_key == idempotency_key,
        )
    )
    if existing:
        return existing
    before = projection_health(db, principal.tenant_id)
    generation, rebuilt = rebuild_projection(db, principal.tenant_id)
    after = projection_health(db, principal.tenant_id)
    job = Job(
        tenant_id=principal.tenant_id,
        kind="projection_reconcile",
        status="completed",
        progress=100,
        payload={"backend": "postgres-projection", "operation": "reconcile"},
        result={
            "status": after["status"],
            "rebuilt": rebuilt,
            "before": before,
            "after": after,
            "projection_checkpoint": generation.id,
        },
        idempotency_key=idempotency_key,
        correlation_id=request.state.correlation_id,
    )
    db.add(job)
    db.flush()
    audit(
        db,
        principal,
        "projection.reconcile",
        "tenant",
        principal.tenant_id,
        request.state.correlation_id,
        job.result,
    )
    db.commit()
    return job


@app.post("/api/v1/admin/projections/rebuild", response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
def rebuild_projections(
    payload: ProjectionRebuildCreate,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    principal: Principal = Depends(require(ADMIN)),
    db: Session = Depends(get_db),
) -> Job:
    if not idempotency_key:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "Idempotency-Key is required")
    existing = db.scalar(
        select(Job).where(
            Job.tenant_id == principal.tenant_id,
            Job.kind == "projection_rebuild",
            Job.idempotency_key == idempotency_key,
        )
    )
    if existing:
        if existing.payload != payload.model_dump():
            raise HTTPException(status.HTTP_409_CONFLICT, "Idempotency-Key was already used for another rebuild")
        return existing
    before = projection_health(db, principal.tenant_id)
    generation, rebuilt = rebuild_projection(
        db,
        principal.tenant_id,
        payload.model_id,
        force=payload.force or before["status"] != "consistent",
    )
    after = projection_health(db, principal.tenant_id)
    job = Job(
        tenant_id=principal.tenant_id,
        kind="projection_rebuild",
        status="completed",
        progress=100,
        payload=payload.model_dump(),
        result={
            "status": after["status"],
            "rebuilt": rebuilt,
            "before": before,
            "after": after,
            "projection_checkpoint": generation.id,
        },
        idempotency_key=idempotency_key,
        correlation_id=request.state.correlation_id,
    )
    db.add(job)
    db.flush()
    audit(
        db,
        principal,
        "projection.rebuild",
        "tenant",
        principal.tenant_id,
        request.state.correlation_id,
        job.result,
    )
    db.commit()
    return job


@app.get("/api/v1/sources")
def list_sources(
    cursor: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sources = visible_sources(db, principal)
    if cursor:
        sources = [source for source in sources if source.id > cursor]
    page = sources[:limit]
    return {
        "items": [source_summary(db, source) for source in page],
        "next_cursor": page[-1].id if len(sources) > limit else None,
    }


@app.post("/api/v1/sources/upload", response_model=UploadOut, status_code=status.HTTP_202_ACCEPTED)
async def upload_source(
    request: Request,
    file: Annotated[UploadFile, File()],
    stable_source_key: Annotated[str | None, Form()] = None,
    site_id: Annotated[str | None, Form()] = None,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    principal: Principal = Depends(require(UPLOAD_EVIDENCE)),
    db: Session = Depends(get_db),
) -> UploadOut:
    if not idempotency_key:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "Idempotency-Key is required")
    content = await file.read()
    if not content:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Empty files are not accepted")
    try:
        source, revision, job, replay = create_ingestion(
            db,
            principal,
            file.filename or "upload",
            content,
            stable_source_key,
            idempotency_key,
            request.state.correlation_id,
            site_id,
        )
    except EvidenceAccessDenied as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except IdempotencyConflict as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    return UploadOut(
        source=SourceOut.model_validate(source),
        revision_id=revision.id,
        job=JobOut.model_validate(job),
        idempotent_replay=replay,
    )


@app.get("/api/v1/sources/{source_id}", response_model=SourceOut)
def get_source(
    source_id: str,
    request: Request,
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> Source:
    source = db.get(Source, source_id)
    if not source or source not in visible_sources(db, principal):
        raise _not_found()
    audit(db, principal, "source.read", "source", source.id, request.state.correlation_id)
    db.commit()
    return source


@app.get("/api/v1/sources/{source_id}/revisions")
def revisions(
    source_id: str,
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    source = db.get(Source, source_id)
    if not source or source not in visible_sources(db, principal):
        raise _not_found()
    items = db.scalars(
        select(SourceRevision).where(SourceRevision.source_id == source_id).order_by(SourceRevision.version)
    )
    return {"items": [_serialize(item) | {"content": None} for item in items], "next_cursor": None}


@app.get("/api/v1/revisions/{revision_id}/parse")
def parse_artifact(
    revision_id: str,
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    revision = db.get(SourceRevision, revision_id)
    if not revision:
        raise _not_found()
    assert_tenant(revision.tenant_id, principal)
    source = db.get(Source, revision.source_id)
    if not source or source not in visible_sources(db, principal):
        raise _not_found()
    artifact = db.scalar(select(ParseArtifact).where(ParseArtifact.revision_id == revision_id))
    if not artifact:
        raise _not_found()
    return _serialize(artifact)


@app.get("/api/v1/revisions/{revision_id}/claims")
def revision_claims(
    revision_id: str,
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    revision = db.get(SourceRevision, revision_id)
    if not revision:
        raise _not_found()
    assert_tenant(revision.tenant_id, principal)
    source = db.get(Source, revision.source_id)
    if not source or source not in visible_sources(db, principal):
        raise _not_found()
    claims = db.scalars(select(Claim).where(Claim.revision_id == revision_id))
    return {"items": [_serialize(claim) for claim in claims], "next_cursor": None}


@app.get("/api/v1/revisions/{revision_id}/original")
def revision_original(
    revision_id: str,
    request: Request,
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> Response:
    revision = db.get(SourceRevision, revision_id)
    if not revision:
        raise _not_found()
    assert_tenant(revision.tenant_id, principal)
    source = db.get(Source, revision.source_id)
    if not source or source not in visible_sources(db, principal):
        raise _not_found()

    content = revision.content
    settings = get_settings()
    if settings.app_profile == "aws" and settings.s3_bucket:
        key = f"tenants/{revision.tenant_id}/sources/{source.id}/revisions/{revision.id}/{revision.filename}"
        stored = boto3.client("s3", region_name=settings.aws_region, endpoint_url=settings.aws_endpoint_url).get_object(
            Bucket=settings.s3_bucket, Key=key
        )
        content = stored["Body"].read()

    audit(db, principal, "source.original.read", "source_revision", revision.id, request.state.correlation_id)
    db.commit()
    extension = revision.filename.rsplit(".", 1)[-1].lower() if "." in revision.filename else ""
    media_type = (
        {
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "eml": "message/rfc822",
            "msg": "application/vnd.ms-outlook",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        }.get(extension)
        or mimetypes.guess_type(revision.filename)[0]
        or "application/octet-stream"
    )
    disposition = f"inline; filename*=UTF-8''{quote(revision.filename)}"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": disposition,
            "X-Content-Type-Options": "nosniff",
            "ETag": f'"{revision.content_hash}"',
        },
    )


@app.get("/api/v1/jobs/{job_id}", response_model=JobOut)
def job_status(job_id: str, principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> Job:
    job = db.get(Job, job_id)
    if not job:
        raise _not_found()
    assert_tenant(job.tenant_id, principal)
    return job


@app.get("/api/v1/workspaces")
def list_workspaces(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"items": visible_workspace_summaries(db, principal), "next_cursor": None}


@app.get("/api/v1/workspaces/{workspace_id}/summary")
def get_workspace_summary(
    workspace_id: str, principal: Principal = Depends(current_principal), db: Session = Depends(get_db)
) -> dict[str, Any]:
    workspace = db.get(Workspace, workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    return workspace_summary(db, workspace)


@app.post("/api/v1/workspaces", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    request: Request,
    principal: Principal = Depends(require(MANAGE_WORKSPACE)),
    db: Session = Depends(get_db),
) -> Workspace:
    template_id = payload.template_version_id
    if not template_id:
        template_id = db.scalar(
            select(TemplateVersion.id).where(
                TemplateVersion.tenant_id.is_(None),
                TemplateVersion.key == "project-completeness",
                TemplateVersion.state == "published",
            )
        )
    template = db.get(TemplateVersion, template_id) if template_id else None
    if not template or template.state != "published" or template.tenant_id not in {None, principal.tenant_id}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Published assessment template is unavailable")
    workspace = Workspace(
        tenant_id=principal.tenant_id,
        name=payload.name,
        purpose=payload.purpose,
        template_version_id=template_id,
        member_user_ids=payload.member_user_ids or [principal.user_id],
    )
    db.add(workspace)
    db.flush()
    audit(db, principal, "workspace.create", "workspace", workspace.id, request.state.correlation_id)
    db.commit()
    return workspace


@app.post(
    "/api/v1/workspaces/{workspace_id}/baselines", response_model=BaselineOut, status_code=status.HTTP_201_CREATED
)
def add_baseline(
    workspace_id: str,
    payload: BaselineCreate,
    request: Request,
    principal: Principal = Depends(require(MANAGE_WORKSPACE)),
    db: Session = Depends(get_db),
) -> Baseline:
    workspace = db.get(Workspace, workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    try:
        baseline = create_baseline(db, workspace, payload.revision_ids, principal)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    audit(db, principal, "baseline.create", "baseline", baseline.id, request.state.correlation_id)
    db.commit()
    return baseline


@app.get("/api/v1/templates")
def list_templates(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> dict[str, Any]:
    templates = db.scalars(
        select(TemplateVersion).where(
            (TemplateVersion.tenant_id.is_(None)) | (TemplateVersion.tenant_id == principal.tenant_id),
            TemplateVersion.state == "published",
        )
    )
    return {"items": [_serialize(template) for template in templates], "next_cursor": None}


@app.post("/api/v1/workspaces/{workspace_id}/assessment-runs", response_model=AssessmentRunOut, status_code=202)
def start_assessment(
    workspace_id: str,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    principal: Principal = Depends(require(RUN_ASSESSMENT)),
    db: Session = Depends(get_db),
) -> AssessmentRun:
    if not idempotency_key:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "Idempotency-Key is required")
    workspace = db.get(Workspace, workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    existing = db.scalar(
        select(Job).where(
            Job.tenant_id == principal.tenant_id, Job.kind == "assessment", Job.idempotency_key == idempotency_key
        )
    )
    if existing:
        run = db.get(AssessmentRun, existing.payload["run_id"])
        if not run or run.workspace_id != workspace.id:
            raise HTTPException(status.HTTP_409_CONFLICT, "Idempotency-Key was already used for another assessment")
        if existing.status in {"queued", "failed"}:
            enqueue_job(db, existing)
            db.refresh(run)
        return run
    if not workspace.current_baseline_id or not workspace.template_version_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Workspace must pin a baseline and published template")
    baseline = db.get(Baseline, workspace.current_baseline_id)
    template = db.get(TemplateVersion, workspace.template_version_id)
    if (
        not baseline
        or baseline.tenant_id != principal.tenant_id
        or baseline.workspace_id != workspace.id
        or not template
        or template.state != "published"
        or template.tenant_id not in {None, principal.tenant_id}
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "Workspace pinned inputs are unavailable")
    run = AssessmentRun(
        tenant_id=principal.tenant_id,
        workspace_id=workspace.id,
        baseline_id=workspace.current_baseline_id,
        template_version_id=workspace.template_version_id,
    )
    db.add(run)
    db.flush()
    job = Job(
        tenant_id=principal.tenant_id,
        kind="assessment",
        payload={"run_id": run.id},
        idempotency_key=idempotency_key,
        correlation_id=request.state.correlation_id,
    )
    db.add(job)
    db.flush()
    run.job_id = job.id
    audit(db, principal, "assessment.start", "assessment_run", run.id, request.state.correlation_id)
    db.commit()
    enqueue_job(db, job)
    db.refresh(run)
    return run


@app.get("/api/v1/assessment-runs/{run_id}/results")
def assessment_results(
    run_id: str, principal: Principal = Depends(current_principal), db: Session = Depends(get_db)
) -> dict[str, Any]:
    run = db.get(AssessmentRun, run_id)
    if not run:
        raise _not_found()
    assert_tenant(run.tenant_id, principal)
    workspace = db.get(Workspace, run.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    results = db.scalars(select(AssessmentResult).where(AssessmentResult.run_id == run_id))
    return {"items": [_serialize(result) for result in results], "next_cursor": None}


@app.get("/api/v1/proposed-findings")
def proposed_findings(
    principal: Principal = Depends(current_principal), db: Session = Depends(get_db)
) -> dict[str, Any]:
    workspace_ids = [
        workspace.id
        for workspace in db.scalars(select(Workspace).where(Workspace.tenant_id == principal.tenant_id))
        if not workspace.member_user_ids or principal.user_id in workspace.member_user_ids
    ]
    items = db.scalars(
        select(ProposedFinding).where(
            ProposedFinding.tenant_id == principal.tenant_id,
            ProposedFinding.workspace_id.in_(workspace_ids),
        )
    )
    return {"items": [_serialize(item) for item in items], "next_cursor": None}


@app.post("/api/v1/proposed-findings/{proposal_id}/accept", status_code=201)
def accept_proposal(
    proposal_id: str,
    request: Request,
    principal: Principal = Depends(require(MANAGE_WORKSPACE)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    proposal = db.get(ProposedFinding, proposal_id)
    if not proposal:
        raise _not_found()
    assert_tenant(proposal.tenant_id, principal)
    workspace = db.get(Workspace, proposal.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    if proposal.state != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Proposal has already been triaged")
    finding = Finding(
        tenant_id=principal.tenant_id,
        workspace_id=proposal.workspace_id,
        title=f"{proposal.rule_id}: {proposal.condition}",
        result_ids=proposal.result_ids,
    )
    db.add(finding)
    db.flush()
    db.add(
        FindingEvent(
            tenant_id=principal.tenant_id,
            finding_id=finding.id,
            to_status="open",
            rationale="Accepted proposed finding",
            actor_id=principal.user_id,
            expected_version=0,
        )
    )
    proposal.state = "accepted"
    audit(db, principal, "finding.create", "finding", finding.id, request.state.correlation_id)
    db.commit()
    return _serialize(finding) | {"status": "open", "version": 1}


@app.post("/api/v1/findings/{finding_id}/transitions")
def transition_finding(
    finding_id: str,
    payload: FindingTransition,
    request: Request,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    finding = db.get(Finding, finding_id)
    if not finding:
        raise _not_found()
    assert_tenant(finding.tenant_id, principal)
    workspace = db.get(Workspace, finding.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    events = list(
        db.scalars(select(FindingEvent).where(FindingEvent.finding_id == finding.id).order_by(FindingEvent.created_at))
    )
    current = events[-1].to_status if events else None
    allowed = {
        "open": {"under_review", "dismissed"},
        "under_review": {"resolved", "accepted_exception", "dismissed"},
        "resolved": {"open"},
        "accepted_exception": {"open"},
        "dismissed": {"open"},
    }
    if payload.expected_version != len(events) or payload.to_status not in allowed.get(current, set()):
        raise HTTPException(status.HTTP_409_CONFLICT, "Invalid or stale finding transition")
    if payload.to_status in {"resolved", "accepted_exception"} and APPROVE_REPORT not in principal.capabilities:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Approver capability required")
    if payload.to_status not in {"resolved", "accepted_exception"} and MANAGE_WORKSPACE not in principal.capabilities:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Workspace management capability required")
    event = FindingEvent(
        tenant_id=principal.tenant_id,
        finding_id=finding.id,
        from_status=current,
        to_status=payload.to_status,
        rationale=payload.rationale,
        actor_id=principal.user_id,
        expected_version=payload.expected_version,
    )
    db.add(event)
    audit(
        db,
        principal,
        "finding.transition",
        "finding",
        finding.id,
        request.state.correlation_id,
        {"to_status": payload.to_status},
    )
    db.commit()
    return {"finding_id": finding.id, "status": payload.to_status, "version": len(events) + 1}


@app.get("/api/v1/investigations")
def investigations(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"items": visible_investigation_summaries(db, principal), "next_cursor": None}


@app.post("/api/v1/investigations", response_model=AnalysisOut, status_code=201)
def create_investigation(
    payload: InvestigationCreate,
    request: Request,
    principal: Principal = Depends(require(INVESTIGATE)),
    db: Session = Depends(get_db),
) -> AnalysisResponse:
    workspace = db.get(Workspace, payload.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    try:
        response = investigate(db, workspace, payload.question, principal, request.state.correlation_id)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    db.commit()
    return response


@app.get("/api/v1/investigations/{response_id}", response_model=AnalysisOut)
def get_investigation(
    response_id: str, principal: Principal = Depends(current_principal), db: Session = Depends(get_db)
) -> AnalysisResponse:
    response = db.get(AnalysisResponse, response_id)
    if not response:
        raise _not_found()
    assert_tenant(response.tenant_id, principal)
    workspace = db.get(Workspace, response.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    return response


@app.post("/api/v1/citations/validate")
def validate_citation(
    citation: dict[str, Any], principal: Principal = Depends(require(VIEW_EVIDENCE)), db: Session = Depends(get_db)
) -> dict[str, Any]:
    if citation.get("tenant_id") != principal.tenant_id:
        return {"validation_status": "unauthorised"}
    string_fields = (
        "source_id",
        "revision_id",
        "object_hash",
        "parse_artifact_id",
        "parser_version",
        "cited_content_hash",
    )
    if any(not isinstance(citation.get(field), str) for field in string_fields) or not isinstance(
        citation.get("locator"), dict
    ):
        return {"validation_status": "invalid"}
    artifact = db.get(ParseArtifact, citation["parse_artifact_id"])
    revision = db.get(SourceRevision, citation["revision_id"])
    if (
        not artifact
        or not revision
        or artifact.tenant_id != principal.tenant_id
        or revision.tenant_id != principal.tenant_id
        or artifact.revision_id != revision.id
        or artifact.parser_version != citation["parser_version"]
        or revision.content_hash != citation.get("object_hash")
    ):
        return {"validation_status": "invalid"}
    source = db.get(Source, revision.source_id)
    if not source or source.id != citation.get("source_id") or source not in visible_sources(db, principal):
        return {"validation_status": "unauthorised"}
    resolved = resolve_locator(artifact.canonical, citation["locator"], citation["cited_content_hash"])
    return {"validation_status": "valid" if resolved else "invalid", "preview": resolved["text"] if resolved else None}


@app.get("/api/v1/projections/status")
def projection_status(
    principal: Principal = Depends(require(VIEW_EVIDENCE)), db: Session = Depends(get_db)
) -> dict[str, Any]:
    return projection_health(db, principal.tenant_id)


@app.get("/api/v1/search")
def search_evidence(
    request: Request,
    q: str = Query(min_length=2),
    required_ledger_version: int | None = Query(default=None, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        generation, matches = semantic_search(
            db,
            principal,
            q,
            required_ledger_version=required_ledger_version,
            limit=limit,
        )
    except ProjectionUnavailable as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": "projection_unavailable", "health": exc.health}) from exc
    matches = [(claim, score) for claim, score in matches if score > 0]
    audit(
        db,
        principal,
        "evidence.search",
        "tenant",
        principal.tenant_id,
        request.state.correlation_id,
        {
            "query_length": len(q),
            "result_count": len(matches),
            "projection_generation_id": generation.id,
            "required_ledger_version": required_ledger_version,
        },
    )
    db.commit()
    return {
        "items": [_serialize(claim) | {"score": score} for claim, score in matches],
        "next_cursor": None,
        "projection_checkpoint": {
            "generation_id": generation.id,
            "generation": generation.generation,
            "ledger_version": generation.ledger_version,
            "embedding_model_id": generation.embedding_model_id,
        },
    }


@app.get("/api/v1/graph/neighbourhood")
def graph_view(
    request: Request,
    start_type: str = Query(pattern="^(source|revision|claim)$"),
    start_id: str = Query(min_length=1),
    hops: int = Query(default=1, ge=0, le=3),
    direction: str = Query(default="both", pattern="^(out|in|both)$"),
    required_ledger_version: int | None = Query(default=None, ge=0),
    principal: Principal = Depends(require(VIEW_EVIDENCE)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        generation, nodes, edges = graph_neighbourhood(
            db,
            principal,
            start_type,
            start_id,
            hops,
            direction,
            required_ledger_version,
        )
    except ProjectionUnavailable as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, {"code": "projection_unavailable", "health": exc.health}) from exc
    except (LookupError, ValueError) as exc:
        raise _not_found() from exc
    audit(
        db,
        principal,
        "graph.explore",
        start_type,
        start_id,
        request.state.correlation_id,
        {
            "hops": hops,
            "direction": direction,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "projection_generation_id": generation.id,
        },
    )
    db.commit()
    return {
        "nodes": [
            {
                "id": node.id,
                "type": node.node_type,
                "resource_id": node.resource_id,
                "label": node.label,
                "content_hash": node.content_hash,
                "site_id": node.site_id,
                "payload": node.payload,
            }
            for node in nodes
        ],
        "edges": [
            {
                "id": edge.id,
                "from_node_id": edge.from_node_id,
                "to_node_id": edge.to_node_id,
                "relationship_type": edge.relationship_type,
                "site_id": edge.site_id,
            }
            for edge in edges
        ],
        "projection_checkpoint": {
            "generation_id": generation.id,
            "generation": generation.generation,
            "ledger_version": generation.ledger_version,
        },
    }


@app.get("/api/v1/reports")
def reports(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"items": visible_report_summaries(db, principal), "next_cursor": None}


@app.post("/api/v1/reports", response_model=ReportOut, status_code=201)
def generate_report(
    payload: ReportCreate,
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    principal: Principal = Depends(require(GENERATE_REPORT)),
    db: Session = Depends(get_db),
) -> ReportVersion:
    if not idempotency_key:
        raise HTTPException(status.HTTP_428_PRECONDITION_REQUIRED, "Idempotency-Key is required")
    workspace = db.get(Workspace, payload.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    existing = db.scalar(
        select(ReportVersion).where(
            ReportVersion.tenant_id == principal.tenant_id,
            ReportVersion.idempotency_key == idempotency_key,
        )
    )
    if existing:
        if (
            existing.workspace_id != workspace.id
            or existing.content_payload.get("title") != payload.title
            or existing.content_payload.get("summary") != payload.summary
        ):
            raise HTTPException(status.HTTP_409_CONFLICT, "Idempotency-Key was already used for another report")
        return existing
    try:
        report = create_report(db, workspace, payload.title, payload.summary, principal, idempotency_key)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    db.flush()
    audit(
        db,
        principal,
        "report.generate",
        "report_version",
        report.id,
        request.state.correlation_id,
        {"idempotency_key": idempotency_key},
    )
    db.commit()
    return report


@app.post("/api/v1/reports/{report_id}/approve")
def approve_report(
    report_id: str,
    payload: ApprovalCreate,
    request: Request,
    principal: Principal = Depends(require(APPROVE_REPORT)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    report = db.get(ReportVersion, report_id)
    if not report:
        raise _not_found()
    assert_tenant(report.tenant_id, principal)
    workspace = db.get(Workspace, report.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    existing = db.scalar(select(Approval).where(Approval.report_version_id == report.id))
    if existing:
        return _serialize(existing)
    approval = Approval(
        tenant_id=principal.tenant_id,
        report_version_id=report.id,
        approver_id=principal.user_id,
        comment=payload.comment,
        baseline_id=report.baseline_id,
        output_hash=report.output_hash,
    )
    db.add(approval)
    report.state = "approved"
    db.flush()
    audit(
        db,
        principal,
        "report.approve",
        "report_version",
        report.id,
        request.state.correlation_id,
        {"output_hash": report.output_hash},
    )
    db.commit()
    return _serialize(approval)


def _download_report(report_id: str, principal: Principal, db: Session) -> ReportVersion:
    report = db.get(ReportVersion, report_id)
    if not report:
        raise _not_found()
    assert_tenant(report.tenant_id, principal)
    workspace = db.get(Workspace, report.workspace_id)
    if not workspace:
        raise _not_found()
    _assert_workspace_membership(workspace, principal)
    if report.state != "approved":
        raise HTTPException(status.HTTP_409_CONFLICT, "Only approved outputs are downloadable")
    return report


@app.get("/api/v1/reports/{report_id}/download")
def download_report(
    report_id: str, principal: Principal = Depends(current_principal), db: Session = Depends(get_db)
) -> Response:
    report = _download_report(report_id, principal, db)
    return Response(
        report.pdf_content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="report-{report.id}.pdf"'},
    )


@app.get("/api/v1/reports/{report_id}/evidence-pack")
def evidence_pack(
    report_id: str, principal: Principal = Depends(current_principal), db: Session = Depends(get_db)
) -> Response:
    report = _download_report(report_id, principal, db)
    pack = make_evidence_pack(db, report)
    return Response(
        pack,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="evidence-pack-{report.id}.zip"'},
    )


@app.get("/api/v1/audit-events")
def audit_events(
    correlation: str | None = None,
    principal: Principal = Depends(require(VIEW_AUDIT)),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    statement = select(AuditEvent).where(AuditEvent.tenant_id == principal.tenant_id)
    if correlation:
        statement = statement.where(AuditEvent.correlation_id == correlation)
    items = db.scalars(statement.order_by(AuditEvent.created_at.desc()).limit(100))
    return {"items": [_serialize(item) for item in items], "next_cursor": None}
