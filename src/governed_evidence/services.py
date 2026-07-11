import io
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

import boto3
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from governed_evidence.auth import ALL_CAPABILITIES, Principal, assert_tenant
from governed_evidence.config import get_settings
from governed_evidence.investigation_llm import generate_investigation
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
    LedgerCheckpoint,
    Membership,
    MembershipSite,
    ModelCallRecord,
    ParseArtifact,
    ProjectionEdge,
    ProjectionGeneration,
    ProjectionNode,
    ProjectionVector,
    ProposedFinding,
    ReportVersion,
    Site,
    Source,
    SourceRevision,
    SourceSite,
    TemplateVersion,
    Tenant,
    Workspace,
    new_id,
    now,
)
from governed_evidence.parsing import claims_from_parse, parse, resolve_locator, sha256

TEMPLATES = {
    "equipment-readiness": ("Equipment readiness and calibration", ["instrument_calibration"]),
    "analyst-training": ("Analyst training and method/SOP compliance", ["analyst_training"]),
    "deviation-approval": ("Deviation and approval-timing review", ["deviation_disposition", "approval"]),
    "project-completeness": ("Project evidence completeness", ["evidence_relationship"]),
}
NEGATIVE_TERMS = ("missing", "gap", "expired", "late", "mismatch", "out-of-specification", "not approved")


class IdempotencyConflict(ValueError):
    """The same idempotency key was reused for a different command."""


class EvidenceAccessDenied(ValueError):
    """An ingestion identity resolves to evidence unavailable to the actor."""


def can_view_source(db: Session, source: Source, principal: Principal) -> bool:
    if source.tenant_id != principal.tenant_id:
        return False
    if source.allowed_users and principal.user_id not in source.allowed_users:
        return False
    source_site_ids = set(
        db.scalars(
            select(SourceSite.site_id).where(
                SourceSite.tenant_id == principal.tenant_id,
                SourceSite.source_id == source.id,
            )
        )
    )
    return not source_site_ids or not principal.site_ids or bool(source_site_ids.intersection(principal.site_ids))


def audit(
    db: Session,
    principal: Principal,
    action: str,
    resource_type: str,
    resource_id: str,
    correlation_id: str,
    context: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        tenant_id=principal.tenant_id,
        actor_id=principal.user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        correlation_id=correlation_id,
        context=context or {},
    )
    db.add(event)
    return event


def seed(db: Session) -> dict[str, Any]:
    if not db.scalar(select(EnvironmentGeneration.id).where(EnvironmentGeneration.status == "active")):
        db.add(EnvironmentGeneration())
    tenants = [
        ("tenant-demo", "Asterion Materials Laboratory", "asterion-demo"),
        ("tenant-isolation", "Northstar Isolation Laboratory", "northstar-isolation"),
    ]
    for tenant_id, name, slug in tenants:
        if not db.get(Tenant, tenant_id):
            db.add(Tenant(id=tenant_id, name=name, slug=slug))
    db.flush()
    sites = [
        ("site-demo-a", "tenant-demo", "Asterion Melbourne"),
        ("site-demo-b", "tenant-demo", "Asterion Geelong"),
        ("site-isolation-a", "tenant-isolation", "Northstar Melbourne"),
    ]
    for site_id, tenant_id, name in sites:
        if not db.get(Site, site_id):
            db.add(Site(id=site_id, tenant_id=tenant_id, name=name))
    db.flush()
    members = [
        ("tenant-demo", "admin-demo", "Tenant administrator", list(ALL_CAPABILITIES)),
        ("tenant-demo", "steward-demo", "Evidence steward", ["evidence:view", "evidence:upload", "audit:view"]),
        (
            "tenant-demo",
            "assessor-demo",
            "Assessor",
            [
                "evidence:view",
                "workspace:manage",
                "assessment:run",
                "investigation:create",
                "report:generate",
                "audit:view",
            ],
        ),
        (
            "tenant-demo",
            "approver-demo",
            "Approver",
            ["evidence:view", "investigation:create", "report:approve", "audit:view"],
        ),
        ("tenant-demo", "viewer-demo", "Demo viewer", ["evidence:view", "investigation:create"]),
        ("tenant-isolation", "assessor-isolation", "Isolation assessor", list(ALL_CAPABILITIES)),
    ]
    for tenant_id, user_id, display_name, capabilities in members:
        exists = db.scalar(select(Membership).where(Membership.tenant_id == tenant_id, Membership.user_id == user_id))
        if not exists:
            db.add(
                Membership(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    display_name=display_name,
                    capabilities=capabilities,
                )
            )
    member_sites = [
        (tenant_id, user_id, site_id)
        for tenant_id, user_id, *_ in members
        for site_id in (["site-demo-a", "site-demo-b"] if tenant_id == "tenant-demo" else ["site-isolation-a"])
    ]
    for tenant_id, user_id, site_id in member_sites:
        if not db.scalar(
            select(MembershipSite.id).where(
                MembershipSite.tenant_id == tenant_id,
                MembershipSite.user_id == user_id,
                MembershipSite.site_id == site_id,
            )
        ):
            db.add(MembershipSite(tenant_id=tenant_id, user_id=user_id, site_id=site_id))
    for key, (name, rules) in TEMPLATES.items():
        if not db.scalar(
            select(TemplateVersion).where(TemplateVersion.tenant_id.is_(None), TemplateVersion.key == key)
        ):
            db.add(TemplateVersion(key=key, name=name, rule_ids=rules, config={"ontology_version": "core-1"}))
    db.commit()
    seeded_sources = 0
    for tenant_id, user_id, result, site_id in (
        ("tenant-demo", "admin-demo", "calibration gap", "site-demo-a"),
        ("tenant-isolation", "assessor-isolation", "calibration valid", "site-isolation-a"),
    ):
        if not db.scalar(select(Source.id).where(Source.tenant_id == tenant_id)):
            principal = Principal(tenant_id, user_id, frozenset(ALL_CAPABILITIES))
            _, revision, _, _ = create_ingestion(
                db,
                principal,
                "shared-equipment.csv",
                f"instrument,calibration_status,sample,report\nINST-001,{result},S-001,approved\n".encode(),
                "shared-equipment-ledger",
                "seed-source-v1",
                new_id(),
                site_id,
            )
            template_id = db.scalar(select(TemplateVersion.id).where(TemplateVersion.key == "equipment-readiness"))
            workspace = Workspace(
                tenant_id=tenant_id,
                name="Shared equipment readiness",
                purpose="Seeded mock-data readiness review",
                member_user_ids=[user_id, "assessor-demo", "viewer-demo"] if tenant_id == "tenant-demo" else [user_id],
                template_version_id=template_id,
            )
            db.add(workspace)
            db.flush()
            create_baseline(db, workspace, [revision.id], principal)
            seeded_sources += 1
            db.commit()
        source = db.scalar(
            select(Source).where(Source.tenant_id == tenant_id, Source.stable_key == "shared-equipment-ledger")
        )
        if source and not db.scalar(
            select(SourceSite.id).where(SourceSite.source_id == source.id, SourceSite.site_id == site_id)
        ):
            db.add(SourceSite(tenant_id=tenant_id, source_id=source.id, site_id=site_id))
            from governed_evidence.projections import bump_ledger_version

            bump_ledger_version(db, tenant_id)
            db.commit()
    from governed_evidence.projections import rebuild_projection

    for tenant_id, *_ in tenants:
        rebuild_projection(db, tenant_id)
        db.commit()
    return {
        "tenants": 2,
        "memberships": len(members),
        "templates": len(TEMPLATES),
        "seeded_sources": seeded_sources,
    }


def _put_original(revision: SourceRevision) -> None:
    settings = get_settings()
    if not settings.s3_bucket:
        return
    key = f"tenants/{revision.tenant_id}/sources/{revision.source_id}/revisions/{revision.id}/{revision.filename}"
    boto3.client("s3", region_name=settings.aws_region, endpoint_url=settings.aws_endpoint_url).put_object(
        Bucket=settings.s3_bucket,
        Key=key,
        Body=revision.content,
        ServerSideEncryption="AES256",
        Metadata={"sha256": revision.content_hash},
    )


def enqueue_job(db: Session, job: Job) -> None:
    settings = get_settings()
    if settings.eager_jobs:
        process_job(db, job)
    elif settings.sqs_queue_url:
        kwargs: dict[str, Any] = {
            "QueueUrl": settings.sqs_queue_url,
            "MessageBody": json.dumps({"job_id": job.id, "tenant_id": job.tenant_id, "kind": job.kind}),
        }
        if settings.sqs_queue_url.endswith(".fifo"):
            kwargs["MessageGroupId"] = job.tenant_id
            kwargs["MessageDeduplicationId"] = job.id
        boto3.client("sqs", region_name=settings.aws_region, endpoint_url=settings.aws_endpoint_url).send_message(
            **kwargs
        )


def create_ingestion(
    db: Session,
    principal: Principal,
    filename: str,
    content: bytes,
    stable_key: str | None,
    idempotency_key: str,
    correlation_id: str,
    site_id: str | None = None,
) -> tuple[Source, SourceRevision, Job, bool]:
    if site_id:
        site = db.get(Site, site_id)
        if (
            not site
            or site.tenant_id != principal.tenant_id
            or (principal.site_ids and site_id not in principal.site_ids)
        ):
            raise EvidenceAccessDenied("Upload site is not available in this access context")
    content_hash = sha256(content)
    request_fingerprint = sha256(
        json.dumps(
            {"content_hash": content_hash, "filename": filename, "stable_key": stable_key},
            sort_keys=True,
            separators=(",", ":"),
        )
    )
    replay = db.scalar(
        select(Job).where(
            Job.tenant_id == principal.tenant_id,
            Job.kind == "ingestion",
            Job.idempotency_key == idempotency_key,
        )
    )
    if replay:
        if replay.payload.get("request_fingerprint") != request_fingerprint:
            raise IdempotencyConflict("Idempotency-Key was already used for a different upload")
        revision = db.get(SourceRevision, replay.payload["revision_id"])
        source = db.get(Source, revision.source_id) if revision else None
        if not revision or not source:
            msg = "Idempotency record is inconsistent"
            raise RuntimeError(msg)
        if not can_view_source(db, source, principal):
            raise EvidenceAccessDenied("Upload is not available in this access context")
        if replay.status in {"queued", "failed"}:
            enqueue_job(db, replay)
            db.refresh(replay)
        return source, revision, replay, True
    revision = db.scalar(
        select(SourceRevision).where(
            SourceRevision.tenant_id == principal.tenant_id,
            SourceRevision.content_hash == content_hash,
        )
    )
    if revision:
        source = db.get(Source, revision.source_id)
        if source is None or source.tenant_id != principal.tenant_id:
            msg = "Source active revision is missing"
            raise RuntimeError(msg)
        if not can_view_source(db, source, principal):
            raise EvidenceAccessDenied("Upload is not available in this access context")
    else:
        source = (
            db.scalar(select(Source).where(Source.tenant_id == principal.tenant_id, Source.stable_key == stable_key))
            if stable_key
            else None
        )
        if not source:
            source = Source(
                tenant_id=principal.tenant_id,
                title=filename,
                stable_key=stable_key,
                content_hash=content_hash,
            )
            db.add(source)
            db.flush()
        elif not can_view_source(db, source, principal):
            raise EvidenceAccessDenied("Upload is not available in this access context")
        if site_id and not db.scalar(
            select(SourceSite.id).where(SourceSite.source_id == source.id, SourceSite.site_id == site_id)
        ):
            db.add(SourceSite(tenant_id=principal.tenant_id, source_id=source.id, site_id=site_id))
        existing_count = (
            db.scalar(select(func.count(SourceRevision.id)).where(SourceRevision.source_id == source.id)) or 0
        )
        revision = SourceRevision(
            tenant_id=principal.tenant_id,
            source_id=source.id,
            version=existing_count + 1,
            filename=filename,
            source_format=filename.rsplit(".", 1)[-1].lower(),
            content_hash=content_hash,
            content=content,
            ingestion_manifest={"mock_data_only": True, "content_length": len(content), "stable_key": stable_key},
        )
        db.add(revision)
        db.flush()
        source.content_hash = content_hash
        source.active_revision_id = revision.id
        _put_original(revision)
        from governed_evidence.projections import bump_ledger_version

        bump_ledger_version(db, principal.tenant_id)
    job = Job(
        tenant_id=principal.tenant_id,
        kind="ingestion",
        payload={"revision_id": revision.id, "request_fingerprint": request_fingerprint},
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    db.add(job)
    audit(db, principal, "source.upload", "source", source.id, correlation_id, {"revision_id": revision.id})
    db.commit()
    enqueue_job(db, job)
    db.commit()
    return source, revision, job, False


def process_job(db: Session, job: Job) -> None:
    if job.status in {"completed", "dead_letter"}:
        return
    job.status = "running"
    job.attempts += 1
    try:
        if job.kind == "ingestion":
            revision = db.get(SourceRevision, job.payload["revision_id"])
            if not revision or revision.tenant_id != job.tenant_id:
                raise ValueError("Tenant-scoped revision not found")
            canonical = parse(revision.content, revision.filename)
            artifact = db.scalar(
                select(ParseArtifact).where(
                    ParseArtifact.revision_id == revision.id,
                    ParseArtifact.parser_version == "deterministic-1",
                )
            )
            if not artifact:
                artifact = ParseArtifact(
                    tenant_id=job.tenant_id,
                    revision_id=revision.id,
                    canonical=canonical,
                    content_hash=sha256(json.dumps(canonical, sort_keys=True)),
                )
                db.add(artifact)
                db.flush()
                for proposed in claims_from_parse(canonical):
                    db.add(
                        Claim(
                            tenant_id=job.tenant_id,
                            revision_id=revision.id,
                            parse_artifact_id=artifact.id,
                            **proposed,
                        )
                    )
                db.flush()
                from governed_evidence.projections import rebuild_projection

                rebuild_projection(db, job.tenant_id)
            job.result = {
                "revision_id": revision.id,
                "parse_artifact_id": artifact.id,
                "item_count": canonical["item_count"],
            }
        elif job.kind == "assessment":
            run = db.get(AssessmentRun, job.payload["run_id"])
            if not run or run.tenant_id != job.tenant_id:
                raise ValueError("Tenant-scoped assessment run not found")
            execute_assessment(db, run)
            job.result = {"run_id": run.id}
        else:
            raise ValueError(f"Unknown job kind: {job.kind}")
        job.status = "completed"
        job.progress = 100
    except Exception as exc:  # worker boundary records bounded failure, never document data
        job.status = "failed" if job.attempts < 3 else "dead_letter"
        job.error = type(exc).__name__
    finally:
        db.commit()


def visible_sources(db: Session, principal: Principal) -> list[Source]:
    sources = list(
        db.scalars(select(Source).where(Source.tenant_id == principal.tenant_id).order_by(Source.created_at.desc()))
    )
    return [source for source in sources if can_view_source(db, source, principal)]


def create_baseline(db: Session, workspace: Workspace, revision_ids: list[str], principal: Principal) -> Baseline:
    assert_tenant(workspace.tenant_id, principal)
    visible_revision_ids = {
        revision.id
        for source in visible_sources(db, principal)
        for revision in db.scalars(select(SourceRevision).where(SourceRevision.source_id == source.id))
    }
    selected = revision_ids or [
        source.active_revision_id for source in visible_sources(db, principal) if source.active_revision_id
    ]
    if not set(selected).issubset(visible_revision_ids):
        raise ValueError("Baseline contains unavailable evidence")
    claim_ids = list(
        db.scalars(
            select(Claim.id).where(
                Claim.tenant_id == principal.tenant_id,
                Claim.revision_id.in_(selected),
                Claim.state == "active",
            )
        )
    )
    baseline = Baseline(
        tenant_id=principal.tenant_id,
        workspace_id=workspace.id,
        revision_ids=selected,
        claim_ids=claim_ids,
        created_by=principal.user_id,
    )
    db.add(baseline)
    db.flush()
    workspace.current_baseline_id = baseline.id
    workspace.version += 1
    return baseline


def execute_assessment(db: Session, run: AssessmentRun) -> None:
    baseline = db.get(Baseline, run.baseline_id)
    template = db.get(TemplateVersion, run.template_version_id)
    if (
        not baseline
        or not template
        or baseline.tenant_id != run.tenant_id
        or baseline.workspace_id != run.workspace_id
        or template.tenant_id not in {None, run.tenant_id}
    ):
        raise ValueError("Pinned assessment inputs are unavailable")
    claims = list(db.scalars(select(Claim).where(Claim.id.in_(baseline.claim_ids), Claim.tenant_id == run.tenant_id)))
    for rule_id in template.rule_ids:
        relevant = [claim for claim in claims if claim.claim_type == rule_id]
        negatives = [
            claim for claim in relevant if any(term in claim.value.get("text", "").lower() for term in NEGATIVE_TERMS)
        ]
        positives = [claim for claim in relevant if claim not in negatives]
        if negatives and positives:
            status = "contradictory"
        elif negatives:
            status = "not_satisfied"
        elif positives:
            status = "satisfied"
        else:
            status = "indeterminate"
        result = AssessmentResult(
            tenant_id=run.tenant_id,
            run_id=run.id,
            rule_id=rule_id,
            status=status,
            details={
                "freshness": "not_modelled",
                "confidence": min((claim.confidence for claim in relevant), default=None),
                "completeness": len(relevant),
            },
            evidence_claim_ids=[claim.id for claim in relevant],
            execution_trace={
                "algorithm": "typed-evidence-presence-v1",
                "inputs": [claim.id for claim in relevant],
                "negative_terms": list(NEGATIVE_TERMS),
            },
        )
        db.add(result)
        db.flush()
        if status in {"not_satisfied", "indeterminate", "contradictory"}:
            proposal = db.scalar(
                select(ProposedFinding).where(
                    ProposedFinding.workspace_id == run.workspace_id,
                    ProposedFinding.baseline_id == run.baseline_id,
                    ProposedFinding.rule_id == rule_id,
                    ProposedFinding.condition == status,
                )
            )
            if proposal:
                proposal.result_ids = sorted(set([*proposal.result_ids, result.id]))
            else:
                db.add(
                    ProposedFinding(
                        tenant_id=run.tenant_id,
                        workspace_id=run.workspace_id,
                        baseline_id=run.baseline_id,
                        rule_id=rule_id,
                        condition=status,
                        result_ids=[result.id],
                    )
                )
    run.status = "completed"


def investigate(
    db: Session, workspace: Workspace, question: str, principal: Principal, correlation_id: str
) -> AnalysisResponse:
    assert_tenant(workspace.tenant_id, principal)
    baseline = db.get(Baseline, workspace.current_baseline_id)
    if not baseline or baseline.tenant_id != principal.tenant_id or baseline.workspace_id != workspace.id:
        raise ValueError("Workspace has no evidence baseline")
    visible_source_ids = [source.id for source in visible_sources(db, principal)]
    visible_revision_ids = (
        list(
            db.scalars(
                select(SourceRevision.id).where(
                    SourceRevision.tenant_id == principal.tenant_id,
                    SourceRevision.source_id.in_(visible_source_ids),
                )
            )
        )
        if visible_source_ids
        else []
    )
    terms = {term.strip(".,?!").lower() for term in question.split() if len(term.strip(".,?!")) > 3}
    claims = (
        list(
            db.scalars(
                select(Claim).where(
                    Claim.tenant_id == principal.tenant_id,
                    Claim.id.in_(baseline.claim_ids),
                    Claim.revision_id.in_(visible_revision_ids),
                )
            )
        )
        if visible_revision_ids
        else []
    )

    def searchable(claim: Claim) -> str:
        return f"{claim.value.get('text', '')} {json.dumps(claim.locator, sort_keys=True)}".lower()

    ranked = sorted(claims, key=lambda claim: sum(term in searchable(claim) for term in terms), reverse=True)
    selected = [claim for claim in ranked if any(term in searchable(claim) for term in terms)][:3]
    citations = []
    for claim in selected:
        artifact = db.get(ParseArtifact, claim.parse_artifact_id)
        revision = db.get(SourceRevision, claim.revision_id)
        source = db.get(Source, revision.source_id) if revision else None
        if (
            not artifact
            or not revision
            or not source
            or artifact.tenant_id != principal.tenant_id
            or revision.tenant_id != principal.tenant_id
            or source.tenant_id != principal.tenant_id
            or artifact.revision_id != revision.id
            or (source.allowed_users and principal.user_id not in source.allowed_users)
        ):
            continue
        resolved = resolve_locator(artifact.canonical, claim.locator, claim.cited_content_hash)
        if not resolved:
            continue
        citations.append(
            {
                "tenant_id": principal.tenant_id,
                "source_id": source.id,
                "revision_id": revision.id,
                "object_hash": revision.content_hash,
                "parse_artifact_id": artifact.id,
                "parser_version": artifact.parser_version,
                "locator": claim.locator,
                "cited_content_hash": claim.cited_content_hash,
                "preview": resolved["text"][:240],
                "validation_status": "valid",
            }
        )
    response = generate_investigation(
        db=db,
        workspace=workspace,
        baseline=baseline,
        question=question,
        principal=principal,
        correlation_id=correlation_id,
        citations=citations,
        candidate_claim_ids=[claim.id for claim in claims],
        selected_claim_ids=[claim.id for claim in selected],
    )
    audit(
        db,
        principal,
        "investigation.create",
        "analysis_response",
        response.id,
        correlation_id,
        {
            "baseline_id": baseline.id,
            "model_call_record_id": response.retrieval_trace["model_call_record_id"],
            "generation_status": response.retrieval_trace["generation_status"],
        },
    )
    return response


def render_report(title: str, summary: str, workspace: Workspace, baseline: Baseline) -> bytes:
    output = io.BytesIO()
    canvas = Canvas(output, pagesize=A4, invariant=1)
    canvas.setTitle(title)
    canvas.setFont("Helvetica-Bold", 16)
    canvas.drawString(50, 800, "MOCK DATA / NON-PRODUCTION")
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(50, 770, title[:80])
    canvas.setFont("Helvetica", 10)
    canvas.drawString(50, 745, f"Assessment workspace: {workspace.name}"[:100])
    canvas.drawString(50, 725, f"Evidence baseline: {baseline.id}")
    canvas.drawString(50, 700, summary[:100])
    canvas.save()
    return output.getvalue()


def create_report(
    db: Session,
    workspace: Workspace,
    title: str,
    summary: str,
    principal: Principal,
    idempotency_key: str,
) -> ReportVersion:
    assert_tenant(workspace.tenant_id, principal)
    baseline = db.get(Baseline, workspace.current_baseline_id)
    if not baseline or baseline.tenant_id != principal.tenant_id or baseline.workspace_id != workspace.id:
        raise ValueError("Workspace has no evidence baseline")
    version = (
        db.scalar(select(func.count(ReportVersion.id)).where(ReportVersion.workspace_id == workspace.id)) or 0
    ) + 1
    payload = {
        "title": title,
        "summary": summary,
        "classification": "MOCK DATA / NON-PRODUCTION",
        "template_version": "report-1",
    }
    pdf = render_report(title, summary, workspace, baseline)
    report = ReportVersion(
        tenant_id=principal.tenant_id,
        workspace_id=workspace.id,
        baseline_id=baseline.id,
        version=version,
        content_payload=payload,
        pdf_content=pdf,
        output_hash=sha256(pdf),
        idempotency_key=idempotency_key,
    )
    db.add(report)
    return report


def make_evidence_pack(db: Session, report: ReportVersion) -> bytes:
    approval = db.scalar(select(Approval).where(Approval.report_version_id == report.id))
    manifest = {
        "schema_version": "1.0",
        "classification": "MOCK DATA / NON-PRODUCTION",
        "report_id": report.id,
        "baseline_id": report.baseline_id,
        "report_sha256": report.output_hash,
        "approval_id": approval.id if approval else None,
    }
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(
            (
                ("manifest.json", json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()),
                ("report.pdf", report.pdf_content),
            )
        ):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, data)
    return output.getvalue()


def _json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, bytes):
        return {"sha256": sha256(value), "size": len(value)}
    return value


def _archive_rows(db: Session, model: type[Any], *, omitted: set[str] | None = None) -> list[dict[str, Any]]:
    omitted = omitted or set()
    rows = []
    for item in db.scalars(select(model).order_by(model.id)):
        rows.append(
            {
                column.name: _json_value(getattr(item, column.name))
                for column in model.__table__.columns
                if column.name not in omitted
            }
        )
    return rows


def _write_environment_archive(generation_id: str, content: bytes, content_hash: str) -> str:
    settings = get_settings()
    key = f"environment-generations/{generation_id}/archive-{content_hash}.json"
    if settings.archive_bucket:
        boto3.client("s3", region_name=settings.aws_region, endpoint_url=settings.aws_endpoint_url).put_object(
            Bucket=settings.archive_bucket,
            Key=key,
            Body=content,
            ContentType="application/json",
            Metadata={"sha256": content_hash, "classification": "mock-data-non-production"},
        )
        return f"s3://{settings.archive_bucket}/{key}"
    destination = Path(settings.object_store_path) / "archives" / key
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
    return str(destination.resolve())


def archive_and_reset_environment(
    db: Session, principal: Principal, job: Job, correlation_id: str
) -> EnvironmentGeneration:
    generation = db.scalar(
        select(EnvironmentGeneration)
        .where(EnvironmentGeneration.status == "active")
        .order_by(EnvironmentGeneration.created_at.desc())
        .with_for_update()
    )
    if not generation or generation.status != "active":
        raise ValueError("No active environment generation is available")
    generation.status = "resetting"
    generation.reset_job_id = job.id
    job.status = "running"
    job.progress = 10
    audit(
        db,
        principal,
        "environment.reset.start",
        "environment_generation",
        generation.id,
        correlation_id,
        {"job_id": job.id},
    )
    db.flush()

    archive = {
        "schema_version": "1.0",
        "classification": "MOCK DATA / NON-PRODUCTION",
        "environment_generation_id": generation.id,
        "analysis_responses": _archive_rows(db, AnalysisResponse),
        "model_call_records": _archive_rows(db, ModelCallRecord),
        "approvals": _archive_rows(db, Approval),
        "audit_events": _archive_rows(db, AuditEvent),
        "finding_events": _archive_rows(db, FindingEvent),
        "findings": _archive_rows(db, Finding),
        "jobs": _archive_rows(db, Job),
        "report_manifests": _archive_rows(db, ReportVersion, omitted={"pdf_content"}),
    }
    content = json.dumps(archive, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    archive_hash = sha256(content)
    archive_uri = _write_environment_archive(generation.id, content, archive_hash)

    # Preserve tenants, memberships, jobs, audit events, and generation records.
    # Governed resource identifiers are regenerated by seed() and never reused.
    for model in (
        ProjectionVector,
        ProjectionEdge,
        ProjectionNode,
        ProjectionGeneration,
        Approval,
        ReportVersion,
        FindingEvent,
        Finding,
        ProposedFinding,
        AssessmentResult,
        AssessmentRun,
        ModelCallRecord,
        AnalysisResponse,
        Baseline,
        Workspace,
        Claim,
        ParseArtifact,
        SourceRevision,
        SourceSite,
        Source,
    ):
        db.execute(delete(model))
    db.execute(delete(LedgerCheckpoint))
    db.execute(delete(Job).where(Job.id != job.id))
    generation.status = "archived"
    generation.archive_uri = archive_uri
    generation.archive_hash = archive_hash
    generation.archived_at = now()
    new_generation = EnvironmentGeneration(status="active")
    db.add(new_generation)
    db.commit()

    seed(db)
    job.status = "completed"
    job.progress = 100
    job.result = {
        "archived_generation_id": generation.id,
        "archive_uri": archive_uri,
        "archive_hash": archive_hash,
        "environment_generation_id": new_generation.id,
    }
    audit(
        db,
        principal,
        "environment.reset.complete",
        "environment_generation",
        new_generation.id,
        correlation_id,
        {"archive_hash": archive_hash, "archived_generation_id": generation.id, "job_id": job.id},
    )
    db.commit()
    return new_generation


def correlation_id() -> str:
    return new_id()
