"""Permission-filtered UI read models assembled only from governed records."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from governed_evidence.auth import Principal
from governed_evidence.models import (
    AnalysisResponse,
    Approval,
    AssessmentResult,
    AssessmentRun,
    Baseline,
    Claim,
    Finding,
    FindingEvent,
    Job,
    Membership,
    ParseArtifact,
    ProposedFinding,
    ReportVersion,
    Site,
    Source,
    SourceRevision,
    SourceSite,
    TemplateVersion,
    Tenant,
    Workspace,
)
from governed_evidence.projections import projection_health
from governed_evidence.services import visible_sources

CLASSIFICATION = "MOCK DATA / NON-PRODUCTION"


def _iso(value: datetime | None) -> str:
    return (value or datetime.now(UTC)).isoformat()


def _collection(source: Source) -> str:
    key = (source.stable_key or source.title).lower()
    if "calibrat" in key:
        return "Equipment governance"
    if "assay" in key:
        return "Assay records"
    if "deviation" in key:
        return "Deviation records"
    if "approval" in key:
        return "Approval records"
    if "formulation" in key:
        return "Material formulations"
    if "sop" in key:
        return "Controlled procedures"
    return "Governed evidence"


def source_summary(db: Session, source: Source) -> dict[str, Any]:
    revision = db.get(SourceRevision, source.active_revision_id) if source.active_revision_id else None
    claims = db.scalar(select(func.count(Claim.id)).where(Claim.revision_id == revision.id)) if revision else 0
    site_names = list(
        db.scalars(
            select(Site.name)
            .join(SourceSite, SourceSite.site_id == Site.id)
            .where(SourceSite.source_id == source.id)
            .order_by(Site.name)
        )
    )
    parse_artifact = (
        db.scalar(select(ParseArtifact).where(ParseArtifact.revision_id == revision.id)) if revision else None
    )
    return {
        "id": source.id,
        "tenant_id": source.tenant_id,
        "name": source.title,
        "format": revision.source_format.upper() if revision else source.title.rsplit(".", 1)[-1].upper(),
        "collection": _collection(source),
        "site": ", ".join(site_names) if site_names else "Tenant-wide",
        "version": revision.version if revision else 0,
        "status": "active" if parse_artifact else "candidate",
        "claims": int(claims or 0),
        "owner": "Governed corpus ingestion",
        "updated": _iso(revision.created_at if revision else source.created_at),
        "hash": f"sha256:{source.content_hash}",
        "classification": CLASSIFICATION,
        "stable_key": source.stable_key,
        "parse_version": parse_artifact.parser_version if parse_artifact else None,
        "parse_hash": parse_artifact.content_hash if parse_artifact else None,
        "activeRevisionId": revision.id if revision else None,
    }


def visible_source_summaries(db: Session, principal: Principal) -> list[dict[str, Any]]:
    return [source_summary(db, source) for source in visible_sources(db, principal)]


def _workspace_results(db: Session, workspace: Workspace) -> tuple[AssessmentRun | None, list[dict[str, Any]]]:
    run = db.scalar(
        select(AssessmentRun)
        .where(AssessmentRun.workspace_id == workspace.id)
        .order_by(AssessmentRun.created_at.desc())
    )
    if not run:
        return None, []
    rows = []
    for result in db.scalars(
        select(AssessmentResult).where(AssessmentResult.run_id == run.id).order_by(AssessmentResult.rule_id)
    ):
        evidence = []
        for claim in db.scalars(select(Claim).where(Claim.id.in_(result.evidence_claim_ids))):
            revision = db.get(SourceRevision, claim.revision_id)
            if revision is None:
                continue
            source = db.get(Source, revision.source_id)
            if source:
                evidence.append(
                    {
                        "source_key": source.stable_key,
                        "source": source.title,
                        "source_id": source.id,
                        "revision_id": revision.id,
                        "claim_id": claim.id,
                        "claim_type": claim.claim_type,
                        "locator": claim.locator,
                        "excerpt": str(claim.value.get("text", "")),
                        "verified": True,
                    }
                )
        rows.append(
            {
                "id": result.id,
                "rule": result.rule_id,
                "label": result.rule_id.replace("-", " ").title(),
                "status": result.status,
                "detail": result.details.get("conclusion", "Deterministic rule completed."),
                "evidence": evidence,
                "rule_version": result.rule_version,
                "execution_trace": result.execution_trace,
            }
        )
    return run, rows


def workspace_summary(db: Session, workspace: Workspace) -> dict[str, Any]:
    baseline = db.get(Baseline, workspace.current_baseline_id) if workspace.current_baseline_id else None
    template = db.get(TemplateVersion, workspace.template_version_id) if workspace.template_version_id else None
    run, results = _workspace_results(db, workspace)
    proposed = int(
        db.scalar(
            select(func.count(ProposedFinding.id)).where(
                ProposedFinding.workspace_id == workspace.id, ProposedFinding.state == "pending"
            )
        )
        or 0
    )
    findings = list(db.scalars(select(Finding).where(Finding.workspace_id == workspace.id)))
    open_findings = 0
    for finding in findings:
        latest = db.scalar(
            select(FindingEvent).where(FindingEvent.finding_id == finding.id).order_by(FindingEvent.created_at.desc())
        )
        if latest and latest.to_status in {"open", "under_review"}:
            open_findings += 1
    reports = list(db.scalars(select(ReportVersion).where(ReportVersion.workspace_id == workspace.id)))
    pending_approvals = sum(report.state == "in_review" for report in reports)
    approved = sum(report.state == "approved" for report in reports)
    progress = 25 if baseline else 0
    progress += 25 if run and run.status == "completed" else 0
    progress += 25 if results and proposed == 0 else 0
    progress += 25 if approved else 0
    status = "Complete" if approved else "In review" if pending_approvals else "Active" if baseline else "Scoping"
    next_action = (
        "Review report approval"
        if pending_approvals
        else "Triage proposed findings"
        if proposed
        else "Run assessment"
        if not results
        else "Generate report"
    )
    revision_ids = baseline.revision_ids if baseline else []
    source_ids = (
        list(db.scalars(select(SourceRevision.source_id).where(SourceRevision.id.in_(revision_ids))))
        if revision_ids
        else []
    )
    sites = (
        list(
            db.scalars(
                select(Site.name)
                .join(SourceSite, SourceSite.site_id == Site.id)
                .where(SourceSite.source_id.in_(source_ids))
                .distinct()
                .order_by(Site.name)
            )
        )
        if source_ids
        else []
    )
    return {
        "id": workspace.id,
        "tenant_id": workspace.tenant_id,
        "name": workspace.name,
        "purpose": workspace.purpose,
        "site": ", ".join(sites) if sites else "Tenant-wide",
        "template": template.name if template else "No template",
        "templateVersion": f"v{template.version}" if template else "Unpinned",
        "templateKey": template.key if template else None,
        "templateConfig": template.config if template else {},
        "baseline": "Pinned evidence baseline" if baseline else "No baseline",
        "baselineVersion": f"v{workspace.version - 1}" if baseline else "Unpinned",
        "baselineId": baseline.id if baseline else None,
        "baselineRevisionCount": len(baseline.revision_ids) if baseline else 0,
        "baselineClaimCount": len(baseline.claim_ids) if baseline else 0,
        "refreshAvailable": False,
        "status": status,
        "openFindings": open_findings,
        "proposedFindings": proposed,
        "pendingApprovals": pending_approvals,
        "activity": _iso((run or workspace).created_at),
        "nextAction": next_action,
        "progress": progress,
        "assessmentRunId": run.id if run else None,
        "results": results,
    }


def visible_workspace_summaries(db: Session, principal: Principal) -> list[dict[str, Any]]:
    workspaces = list(
        db.scalars(
            select(Workspace)
            .where(Workspace.tenant_id == principal.tenant_id, Workspace.status != "archived")
            .order_by(Workspace.created_at)
        )
    )
    return [
        workspace_summary(db, workspace)
        for workspace in workspaces
        if not workspace.member_user_ids or principal.user_id in workspace.member_user_ids
    ]


def investigation_summary(db: Session, response: AnalysisResponse) -> dict[str, Any]:
    workspace = db.get(Workspace, response.workspace_id)
    baseline = db.get(Baseline, response.baseline_id)
    return {
        "id": response.id,
        "question": response.question,
        "workspace": workspace.name if workspace else response.workspace_id,
        "workspace_id": response.workspace_id,
        "baseline": f"Pinned baseline ({len(baseline.revision_ids)} revisions)" if baseline else response.baseline_id,
        "baseline_id": response.baseline_id,
        "status": "complete",
        "answer": response.answer,
        "citations": response.citations,
        "unsupported": bool(response.retrieval_trace.get("unsupported")),
        "created": _iso(response.created_at),
        "duration": f"{int(response.retrieval_trace.get('latency_ms', 0)) / 1000:.2f} s",
        "correlationId": response.correlation_id,
    }


def visible_investigation_summaries(db: Session, principal: Principal) -> list[dict[str, Any]]:
    workspace_ids = [workspace["id"] for workspace in visible_workspace_summaries(db, principal)]
    responses = db.scalars(
        select(AnalysisResponse)
        .where(AnalysisResponse.tenant_id == principal.tenant_id, AnalysisResponse.workspace_id.in_(workspace_ids))
        .order_by(AnalysisResponse.created_at.desc())
    )
    return [investigation_summary(db, response) for response in responses]


def report_summary(db: Session, report: ReportVersion) -> dict[str, Any]:
    workspace = db.get(Workspace, report.workspace_id)
    template = db.get(TemplateVersion, workspace.template_version_id) if workspace else None
    approval = db.scalar(select(Approval).where(Approval.report_version_id == report.id))
    return {
        "id": report.id,
        "title": report.content_payload.get("title", "Assessment report"),
        "workspace": workspace.name if workspace else report.workspace_id,
        "workspace_id": report.workspace_id,
        "version": f"v{report.version}",
        "baseline": (
            f"Pinned baseline ({report.content_payload.get('baseline', {}).get('revision_count', 0)} revisions)"
        ),
        "baseline_id": report.baseline_id,
        "template": f"{template.name} v{template.version}" if template else "Evidence-derived report v1",
        "status": report.state,
        "updated": _iso(report.created_at),
        "owner": "Governed report pipeline",
        "hash": f"sha256:{report.output_hash}",
        "approvals": 1 if approval else 0,
        "content": report.content_payload,
    }


def visible_report_summaries(db: Session, principal: Principal) -> list[dict[str, Any]]:
    workspace_ids = [workspace["id"] for workspace in visible_workspace_summaries(db, principal)]
    reports = db.scalars(
        select(ReportVersion)
        .where(ReportVersion.tenant_id == principal.tenant_id, ReportVersion.workspace_id.in_(workspace_ids))
        .order_by(ReportVersion.created_at.desc())
    )
    return [report_summary(db, report) for report in reports]


def review_queue(db: Session, principal: Principal) -> list[dict[str, Any]]:
    workspaces = {workspace["id"]: workspace for workspace in visible_workspace_summaries(db, principal)}
    items: list[dict[str, Any]] = []
    for proposal in db.scalars(
        select(ProposedFinding)
        .where(
            ProposedFinding.tenant_id == principal.tenant_id,
            ProposedFinding.workspace_id.in_(workspaces),
            ProposedFinding.state == "pending",
        )
        .order_by(ProposedFinding.id)
    ):
        result = db.get(AssessmentResult, proposal.result_ids[-1]) if proposal.result_ids else None
        detail = result.details.get("conclusion") if result else None
        result_view = next(
            (
                row
                for row in workspaces[proposal.workspace_id].get("results", [])
                if row.get("id") == (result.id if result else None)
            ),
            None,
        )
        items.append(
            {
                "id": proposal.id,
                "kind": "Proposed finding",
                "title": proposal.rule_id.replace("-", " ").title(),
                "workspace": workspaces[proposal.workspace_id]["name"],
                "site": workspaces[proposal.workspace_id]["site"],
                "related": f"Rule: {proposal.rule_id}",
                "reason": detail or f"Deterministic result: {proposal.condition}",
                "age": workspaces[proposal.workspace_id]["activity"],
                "exactTime": workspaces[proposal.workspace_id]["activity"],
                "severity": "high" if proposal.condition == "not_satisfied" else "medium",
                "action": "Triage",
                "href": f"/workspaces/{proposal.workspace_id}?tab=findings",
                "capability": "assessment:run",
                "evidence": result_view.get("evidence", []) if result_view else [],
            }
        )
    for report in db.scalars(
        select(ReportVersion).where(
            ReportVersion.tenant_id == principal.tenant_id,
            ReportVersion.workspace_id.in_(workspaces),
            ReportVersion.state == "in_review",
        )
    ):
        items.append(
            {
                "id": report.id,
                "kind": "Report approval",
                "title": report.content_payload.get("title", "Assessment report"),
                "workspace": workspaces[report.workspace_id]["name"],
                "site": workspaces[report.workspace_id]["site"],
                "related": f"sha256:{report.output_hash}",
                "reason": "Evidence-derived output is awaiting an immutable approval attestation",
                "age": _iso(report.created_at),
                "exactTime": _iso(report.created_at),
                "severity": "low",
                "action": "Review",
                "href": f"/reports?report={report.id}",
                "capability": "report:approve",
                "evidence": report.content_payload,
            }
        )
    return items


def homepage(db: Session, principal: Principal) -> dict[str, Any]:
    tenant = db.get(Tenant, principal.tenant_id)
    projection = projection_health(db, principal.tenant_id)
    jobs = {
        status: int(
            db.scalar(select(func.count(Job.id)).where(Job.tenant_id == principal.tenant_id, Job.status == status)) or 0
        )
        for status in ("queued", "running", "failed")
    }
    return {
        "as_of": _iso(datetime.now(UTC)),
        "correlation_id": f"ledger-{projection.get('ledger_version', 0)}",
        "classification": tenant.classification if tenant else CLASSIFICATION,
        "queue": review_queue(db, principal),
        "workspaces": visible_workspace_summaries(db, principal),
        "sources": visible_source_summaries(db, principal),
        "investigations": visible_investigation_summaries(db, principal),
        "reports": visible_report_summaries(db, principal),
        "health": {
            "evidence_ledger": {"status": "operational", "ledger_version": projection.get("ledger_version", 0)},
            "projection": projection,
            "jobs": jobs,
        },
    }


def principal_summary(db: Session, principal: Principal) -> dict[str, Any]:
    membership = db.scalar(
        select(Membership).where(Membership.tenant_id == principal.tenant_id, Membership.user_id == principal.user_id)
    )
    tenant = db.get(Tenant, principal.tenant_id)
    sites = list(db.scalars(select(Site.name).where(Site.id.in_(principal.site_ids)))) if principal.site_ids else []
    return {
        "user_id": principal.user_id,
        "display_name": membership.display_name if membership else principal.user_id,
        "tenant_name": tenant.name if tenant else principal.tenant_id,
        "site_names": sites,
        "capabilities": sorted(principal.capabilities),
        "global_admin": principal.is_global_admin,
        "bypass_active": principal.bypass_active,
        "admin_reason": principal.admin_reason,
        "admin_context_id": principal.admin_context_id,
    }
