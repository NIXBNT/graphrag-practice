export type PersonaId = "admin" | "steward" | "assessor" | "approver" | "viewer";

export type Capability =
  | "evidence:view"
  | "evidence:upload"
  | "workspace:manage"
  | "assessment:run"
  | "investigation:create"
  | "report:generate"
  | "report:approve"
  | "audit:view"
  | "tenant:admin"
  | "global:admin";

export interface Persona {
  id: PersonaId;
  name: string;
  initials: string;
  title: string;
  tenant: string;
  site: string;
  capabilities: Capability[];
  isGlobalAdmin?: boolean;
}

export interface ApiMeta { as_of?: string; correlation_id?: string; classification?: string }
export interface Paged<T> extends ApiMeta { items: T[]; next_cursor?: string | null }

export type Severity = "critical" | "high" | "medium" | "low";
export type Status = "active" | "candidate" | "complete" | "failed" | "in_review" | "approved" | "draft" | "superseded" | "attention";

export interface QueueItem {
  id: string;
  kind: string;
  title: string;
  workspace: string;
  site: string;
  related: string;
  reason: string;
  age: string;
  exactTime: string;
  severity: Severity;
  action: string;
  href: string;
  capability: Capability;
  evidence?: unknown;
}

export interface AssessmentEvidence {
  source_key?: string;
  source: string;
  source_id?: string;
  revision_id?: string;
  claim_id: string;
  claim_type: string;
  locator: Record<string, unknown>;
  excerpt: string;
  verified: boolean;
}

export interface AssessmentResult {
  id: string;
  rule: string;
  label: string;
  status: string;
  detail: string;
  evidence: AssessmentEvidence[];
  rule_version: string;
  execution_trace: Record<string, unknown>;
}

export interface Workspace {
  id: string;
  name: string;
  purpose: string;
  site: string;
  template: string;
  templateVersion: string;
  baseline: string;
  baselineVersion: string;
  refreshAvailable: boolean;
  status: "Scoping" | "Active" | "In review" | "Complete";
  openFindings: number;
  proposedFindings: number;
  pendingApprovals: number;
  activity: string;
  nextAction: string;
  progress: number;
  templateKey?: string;
  templateConfig?: Record<string, unknown>;
  baselineId?: string;
  baselineRevisionCount?: number;
  baselineClaimCount?: number;
  assessmentRunId?: string;
  results?: AssessmentResult[];
}

export interface EvidenceSource {
  id: string;
  name: string;
  format: "PDF" | "DOCX" | "XLSX" | "CSV" | "JSON" | "EML";
  collection: string;
  site: string;
  version: number;
  status: Status;
  claims: number;
  owner: string;
  updated: string;
  hash: string;
  classification: string;
  stable_key?: string;
  parse_version?: string;
  parse_hash?: string;
  activeRevisionId?: string;
}

export interface GraphNode {
  id: string;
  type: "source" | "revision" | "claim";
  resource_id: string;
  label: string;
  content_hash: string;
  site_id?: string;
  payload: Record<string, unknown>;
}

export interface GraphEdge {
  id: string;
  from_node_id: string;
  to_node_id: string;
  relationship_type: string;
  site_id?: string;
}

export interface GraphNeighbourhood {
  nodes: GraphNode[];
  edges: GraphEdge[];
  projection_checkpoint: { generation_id: string; generation: number; ledger_version: number };
}

export interface Investigation {
  id: string;
  question: string;
  workspace: string;
  baseline: string;
  status: "complete" | "validating" | "failed";
  answer: string;
  citations: Citation[];
  unsupported: boolean;
  created: string;
  duration: string;
  correlationId: string;
}

export interface Citation {
  id: string;
  label: string;
  source: string;
  locator: string;
  excerpt: string;
  verified: boolean;
  sourceId?: string;
  revisionId?: string;
}

export interface Report {
  id: string;
  title: string;
  workspace: string;
  version: string;
  baseline: string;
  template: string;
  status: "draft" | "in_review" | "approved" | "superseded";
  updated: string;
  owner: string;
  hash: string;
  approvals: number;
  workspace_id?: string;
  baseline_id?: string;
  content?: Record<string, unknown>;
}

export interface HomeSummary extends ApiMeta {
  queue: QueueItem[];
  workspaces: Workspace[];
  sources: EvidenceSource[];
  investigations: Investigation[];
  reports: Report[];
  health?: {
    evidence_ledger?: { status: string; ledger_version?: number };
    projection?: Record<string, unknown> & { status?: string; generation?: number; ledger_version?: number };
    jobs?: Record<string, number>;
  };
}

export interface AdminTenant { id: string; name: string; slug: string; classification: string }
export interface AdminContext {
  context_token: string;
  context_id: string;
  tenant: AdminTenant;
  reason: string;
  expires_at: string;
  classification: string;
}

export interface ErrorEnvelope {
  error: { code: string; message: string; details?: unknown };
  correlation_id?: string;
}
