import type { AdminContext, AdminTenant, Persona, ErrorEnvelope, HomeSummary, Investigation, Paged, Report, Workspace, EvidenceSource } from "./types";
import { demoHome, investigations, reports, sources, workspaces } from "./demo-data";
import { getBearerToken, getTokenTenantId, isCognitoMode } from "./auth";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? process.env.NEXT_PUBLIC_API_BASE ?? "/api/v1";
const FALLBACK_ENABLED = process.env.NEXT_PUBLIC_DEMO_FALLBACK !== "false";
const ADMIN_CONTEXT_KEY = "governed-admin-context";

export class ApiError extends Error {
  constructor(message: string, public status: number, public code = "request_failed", public correlationId?: string) {
    super(message);
  }
}

type RequestOptions = RequestInit & { persona?: Persona; idempotencyKey?: string };

function headersFor(options: RequestOptions): Headers {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  headers.set("Accept", "application/json");
  const bearerToken = getBearerToken();
  if (bearerToken) headers.set("Authorization", `Bearer ${bearerToken}`);
  const cognitoTenantId = getTokenTenantId();
  const adminContext = readAdminContext();
  if (adminContext) {
    headers.set("X-Admin-Context", adminContext.context_token);
    headers.set("X-Tenant-ID", adminContext.tenant.id);
  } else if (isCognitoMode && cognitoTenantId) headers.set("X-Tenant-ID", cognitoTenantId);
  if (options.persona && !isCognitoMode) {
    if (options.persona.isGlobalAdmin) {
      headers.set("X-User-ID", "operator-demo");
      headers.set("X-Global-Admin", "true");
    } else {
      headers.set("X-Tenant-ID", "tenant-demo");
      headers.set("X-User-ID", `${options.persona.id}-demo`);
      headers.set("X-Capabilities", options.persona.capabilities.join(","));
    }
  }
  if (options.idempotencyKey) headers.set("Idempotency-Key", options.idempotencyKey);
  return headers;
}

export function readAdminContext(): AdminContext | undefined {
  if (typeof window === "undefined") return undefined;
  try { const value = sessionStorage.getItem(ADMIN_CONTEXT_KEY); return value ? JSON.parse(value) as AdminContext : undefined; } catch { return undefined; }
}

export function storeAdminContext(context?: AdminContext) {
  if (context) sessionStorage.setItem(ADMIN_CONTEXT_KEY, JSON.stringify(context));
  else sessionStorage.removeItem(ADMIN_CONTEXT_KEY);
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: headersFor(options),
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) {
    let envelope: ErrorEnvelope | undefined;
    try { envelope = await response.json() as ErrorEnvelope; } catch { /* no JSON body */ }
    throw new ApiError(envelope?.error.message ?? `Request failed (${response.status})`, response.status, envelope?.error.code, response.headers.get("X-Correlation-ID") ?? envelope?.correlation_id);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function pageItems<T>(payload: unknown): T[] {
  if (Array.isArray(payload)) return payload as T[];
  if (payload && typeof payload === "object" && Array.isArray((payload as { items?: unknown }).items)) return (payload as { items: T[] }).items;
  return [];
}

function record(value: unknown): Record<string, unknown> { return value && typeof value === "object" ? value as Record<string, unknown> : {}; }
function textValue(value: unknown, fallback: string) { return typeof value === "string" && value ? value : fallback; }

function normaliseSource(value: unknown): EvidenceSource {
  const item = record(value); const name = textValue(item.title ?? item.name, "Untitled source");
  const extension = name.split(".").pop()?.toUpperCase(); const format = (["PDF", "DOCX", "XLSX", "CSV", "JSON", "EML"] as const).find((candidate) => candidate === extension) ?? "PDF";
  return { id: textValue(item.id, crypto.randomUUID()), name, format, collection: textValue(item.collection, "Governed evidence"), site: textValue(item.site, "Authorised scope"), version: typeof item.version === "number" ? item.version : 1, status: item.active_revision_id ? "active" : "candidate", claims: typeof item.claims === "number" ? item.claims : 0, owner: textValue(item.owner, "Governed ingestion"), updated: textValue(item.updated ?? item.created_at, "Recently"), hash: textValue(item.content_hash ?? item.hash, "Hash pending"), classification: textValue(item.classification, "Internal · mock data") };
}

function normaliseWorkspace(value: unknown): Workspace {
  const item = record(value); const statusValue = textValue(item.status, "Active");
  const status: Workspace["status"] = statusValue === "complete" ? "Complete" : statusValue === "in_review" ? "In review" : statusValue === "scoping" ? "Scoping" : "Active";
  return { id: textValue(item.id, crypto.randomUUID()), name: textValue(item.name, "Assessment workspace"), purpose: textValue(item.purpose, "Governed assessment work"), site: textValue(item.site, "Authorised scope"), template: textValue(item.template, "Published assessment template"), templateVersion: textValue(item.template_version ?? item.template_version_id, "Pinned"), baseline: textValue(item.baseline, "Evidence baseline"), baselineVersion: textValue(item.baseline_version ?? item.current_baseline_id, "Not yet pinned"), refreshAvailable: Boolean(item.refresh_available), status, openFindings: Number(item.open_findings ?? 0), proposedFindings: Number(item.proposed_findings ?? 0), pendingApprovals: Number(item.pending_approvals ?? 0), activity: textValue(item.activity ?? item.updated_at, "Recently"), nextAction: textValue(item.next_action, status === "Scoping" ? "Complete scope" : "Open workspace"), progress: Number(item.progress ?? (status === "Complete" ? 100 : 50)) };
}

function normaliseInvestigation(value: unknown, workspaceList = workspaces): Investigation {
  const item = record(value); const citationsRaw = Array.isArray(item.citations) ? item.citations : [];
  return { id: textValue(item.id, crypto.randomUUID()), question: textValue(item.question, "Investigation"), workspace: workspaceList.find((workspace) => workspace.id === item.workspace_id)?.name ?? textValue(item.workspace, textValue(item.workspace_id, "Authorised workspace")), baseline: textValue(item.baseline, textValue(item.baseline_id, "Pinned baseline")), status: item.status === "failed" ? "failed" : item.status === "validating" ? "validating" : "complete", answer: textValue(item.answer, "The analysis response is being prepared."), citations: citationsRaw.map((citation, index) => { const cite = record(citation); const locator = record(cite.locator); return { id: textValue(cite.id, `citation-${index + 1}`), label: textValue(cite.label, `Citation ${index + 1}`), source: textValue(cite.source ?? cite.source_id, "Governed source"), locator: textValue(cite.display_locator ?? cite.locator, JSON.stringify(locator)), excerpt: textValue(cite.excerpt ?? cite.preview, "Open the source to inspect this cited content."), verified: cite.validation_status !== "invalid" && cite.validation_status !== "unauthorised" }; }), unsupported: Boolean(item.unsupported), created: textValue(item.created ?? item.created_at, "Recently"), duration: textValue(item.duration, "Recorded"), correlationId: textValue(item.correlation_id, "Correlation unavailable") };
}

function normaliseReport(value: unknown, workspaceList = workspaces): Report {
  const item = record(value); const version = item.version; const statusValue = textValue(item.status ?? item.state, "draft");
  return { id: textValue(item.id, crypto.randomUUID()), title: textValue(item.title ?? record(item.content_payload).title, "Assessment report"), workspace: workspaceList.find((workspace) => workspace.id === item.workspace_id)?.name ?? textValue(item.workspace, textValue(item.workspace_id, "Assessment workspace")), version: typeof version === "number" ? `v${version}` : textValue(version, "v1"), baseline: textValue(item.baseline ?? item.baseline_id, "Pinned baseline"), template: textValue(item.template, "Versioned HTML report"), status: (["draft", "in_review", "approved", "superseded"].includes(statusValue) ? statusValue : "draft") as Report["status"], updated: textValue(item.updated ?? item.created_at, "Recently"), owner: textValue(item.owner, "Governed reporting"), hash: textValue(item.output_hash ?? item.hash, "Pending generation"), approvals: Number(item.approvals ?? (statusValue === "approved" ? 1 : 0)) };
}

export const api = {
  bootstrap: (persona: Persona) => request<Record<string, unknown>>("/bootstrap", { persona }),
  sources: (persona: Persona) => request<Paged<EvidenceSource>>("/sources?limit=50", { persona }),
  workspaces: (persona: Persona) => request<Paged<Workspace>>("/workspaces?limit=50", { persona }),
  investigations: (persona: Persona) => request<Paged<Investigation>>("/investigations?limit=50", { persona }),
  reports: (persona: Persona) => request<Paged<Report>>("/reports?limit=50", { persona }),
  uploadSource: (file: File, _collection: string, persona: Persona) => {
    const body = new FormData();
    body.append("file", file);
    return request<Record<string, unknown>>("/sources/upload", { method: "POST", body, persona, idempotencyKey: crypto.randomUUID() });
  },
  createWorkspace: (payload: Record<string, unknown>, persona: Persona) => request<Workspace>("/workspaces", { method: "POST", body: JSON.stringify(payload), persona, idempotencyKey: crypto.randomUUID() }),
  runAssessment: (workspaceId: string, persona: Persona) => request<Record<string, unknown>>(`/workspaces/${encodeURIComponent(workspaceId)}/assessment-runs`, { method: "POST", body: JSON.stringify({}), persona, idempotencyKey: crypto.randomUUID() }),
  createInvestigation: (question: string, workspaceId: string, _baselineId: string, persona: Persona) => request<Record<string, unknown>>("/investigations", { method: "POST", body: JSON.stringify({ question, workspace_id: workspaceId }), persona, idempotencyKey: crypto.randomUUID() }).then((item) => normaliseInvestigation(item)),
  approveReport: (reportId: string, comment: string, persona: Persona) => request<Record<string, unknown>>(`/reports/${encodeURIComponent(reportId)}/approve`, { method: "POST", body: JSON.stringify({ comment }), persona, idempotencyKey: crypto.randomUUID() }),
  adminTenants: (persona: Persona) => request<AdminTenant[]>("/admin/contexts/tenants", { persona }),
  enterAdminContext: (tenantId: string, reason: string, persona: Persona) => request<AdminContext>("/admin/contexts", { method: "POST", body: JSON.stringify({ tenant_id: tenantId, reason }), persona }),
  exitAdminContext: (persona: Persona) => request<void>("/admin/contexts/exit", { method: "POST", persona }),
};

export type ResourceResult<T> = { data: T; mode: "live" | "demo"; error?: string; correlationId?: string };

export async function loadResources(persona: Persona): Promise<ResourceResult<HomeSummary>> {
  if (persona.isGlobalAdmin && !readAdminContext()) {
    return { data: { ...demoHome, queue: [], workspaces: [], sources: [], investigations: [], correlation_id: "no-admin-context" }, mode: "live" };
  }
  try {
    const bootstrap = await api.bootstrap(persona);
    const homePayload = (bootstrap.homepage ?? bootstrap) as Partial<HomeSummary>;
    const [sourcePayload, workspacePayload, investigationPayload, reportPayload] = await Promise.allSettled([
      api.sources(persona), api.workspaces(persona), api.investigations(persona), api.reports(persona),
    ]);
    const liveSources = sourcePayload.status === "fulfilled" ? pageItems<unknown>(sourcePayload.value).map(normaliseSource) : [];
    const liveWorkspaces = workspacePayload.status === "fulfilled" ? pageItems<unknown>(workspacePayload.value).map(normaliseWorkspace) : [];
    const liveInvestigations = investigationPayload.status === "fulfilled" ? pageItems<unknown>(investigationPayload.value).map((item) => normaliseInvestigation(item, liveWorkspaces)) : [];
    const data: HomeSummary = {
      ...demoHome,
      ...homePayload,
      queue: pageItems(homePayload.queue).length ? pageItems(homePayload.queue) : demoHome.queue,
      sources: liveSources.length ? liveSources : (homePayload.sources ?? sources),
      workspaces: liveWorkspaces.length ? liveWorkspaces : (homePayload.workspaces ?? workspaces),
      investigations: liveInvestigations.length ? liveInvestigations : (homePayload.investigations ?? investigations),
    };
    if (reportPayload.status === "fulfilled" && pageItems<unknown>(reportPayload.value).length) {
      try { sessionStorage.setItem("governed-live-reports", JSON.stringify(pageItems<unknown>(reportPayload.value).map((item) => normaliseReport(item, liveWorkspaces)))); } catch { /* storage unavailable */ }
    }
    return { data, mode: "live" };
  } catch (error) {
    if (!FALLBACK_ENABLED) throw error;
    const apiError = error instanceof ApiError ? error : undefined;
    return { data: demoHome, mode: "demo", error: "The API is temporarily unavailable. Showing the deterministic seeded corpus.", correlationId: apiError?.correlationId };
  }
}

export function availableReports(): Report[] {
  try {
    const live = sessionStorage.getItem("governed-live-reports");
    if (live) return JSON.parse(live) as Report[];
  } catch { /* server or blocked storage */ }
  return reports;
}
