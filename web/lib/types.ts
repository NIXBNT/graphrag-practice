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
}

export interface HomeSummary extends ApiMeta {
  queue: QueueItem[];
  workspaces: Workspace[];
  sources: EvidenceSource[];
  investigations: Investigation[];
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
