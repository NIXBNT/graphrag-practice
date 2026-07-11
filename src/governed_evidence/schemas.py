from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class WireModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TenantOut(WireModel):
    id: str
    name: str
    slug: str
    classification: str


class AdminContextCreate(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=128)
    reason: str = Field(min_length=8, max_length=500)


class SourceOut(WireModel):
    id: str
    tenant_id: str
    title: str
    stable_key: str | None
    content_hash: str
    active_revision_id: str | None
    created_at: datetime


class JobOut(WireModel):
    id: str
    tenant_id: str
    kind: str
    status: str
    progress: int
    result: dict[str, Any] | None
    error: str | None
    correlation_id: str


class UploadOut(WireModel):
    source: SourceOut
    revision_id: str
    job: JobOut
    idempotent_replay: bool = False


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    purpose: str = Field(min_length=1)
    template_version_id: str | None = None
    member_user_ids: list[str] = Field(default_factory=list)


class WorkspaceOut(WireModel):
    id: str
    tenant_id: str
    name: str
    purpose: str
    status: str
    template_version_id: str | None
    current_baseline_id: str | None
    member_user_ids: list[str]
    version: int


class BaselineCreate(BaseModel):
    revision_ids: list[str] = Field(default_factory=list)


class BaselineOut(WireModel):
    id: str
    tenant_id: str
    workspace_id: str
    revision_ids: list[str]
    claim_ids: list[str]
    created_by: str
    created_at: datetime


class AssessmentRunOut(WireModel):
    id: str
    tenant_id: str
    workspace_id: str
    baseline_id: str
    template_version_id: str
    status: str
    job_id: str | None


class InvestigationCreate(BaseModel):
    workspace_id: str
    question: str = Field(min_length=3, max_length=4000)


class AnalysisOut(WireModel):
    id: str
    tenant_id: str
    workspace_id: str
    baseline_id: str
    requester_id: str
    question: str
    answer: str
    citations: list[dict[str, Any]]
    retrieval_trace: dict[str, Any]
    model: str
    correlation_id: str
    created_at: datetime


class ReportCreate(BaseModel):
    workspace_id: str
    title: str = "Assessment report"
    summary: str = "Deterministically generated governed-evidence summary."


class ReportOut(WireModel):
    id: str
    tenant_id: str
    workspace_id: str
    baseline_id: str
    version: int
    state: str
    content_payload: dict[str, Any]
    output_hash: str
    created_at: datetime


class ApprovalCreate(BaseModel):
    comment: str = Field(min_length=1)


class EnvironmentResetCreate(BaseModel):
    confirmation: Literal["RESET MOCK ENVIRONMENT"]


class ProjectionRebuildCreate(BaseModel):
    model_id: Literal["deterministic-hash-embedding-v1", "deterministic-hash-embedding-v2"] = (
        "deterministic-hash-embedding-v1"
    )
    force: bool = False


class FindingTransition(BaseModel):
    to_status: Literal["open", "under_review", "resolved", "accepted_exception", "dismissed"]
    rationale: str = Field(min_length=1)
    expected_version: int


class ErrorDetail(BaseModel):
    code: str
    message: str
    correlation_id: str


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


class Page(BaseModel):
    items: list[dict[str, Any]]
    next_cursor: str | None = None
