import type { AdminContext, AdminTenant, ErrorEnvelope, GraphNeighbourhood, HomeSummary, Investigation, Persona, Workspace } from "./types";
import { getBearerToken, getTokenTenantId, isCognitoMode } from "./auth";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? process.env.NEXT_PUBLIC_API_BASE ?? "/api/v1";
const ADMIN_CONTEXT_KEY = "governed-admin-context";

export const EMPTY_HOME: HomeSummary = {
  classification: "MOCK DATA / NON-PRODUCTION",
  queue: [],
  workspaces: [],
  sources: [],
  investigations: [],
  reports: [],
};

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
  try {
    const value = sessionStorage.getItem(ADMIN_CONTEXT_KEY);
    return value ? JSON.parse(value) as AdminContext : undefined;
  } catch {
    return undefined;
  }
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
    throw new ApiError(
      envelope?.error.message ?? `Request failed (${response.status})`,
      response.status,
      envelope?.error.code,
      response.headers.get("X-Correlation-ID") ?? envelope?.correlation_id,
    );
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

async function requestBlob(path: string, options: RequestOptions = {}): Promise<Blob> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: headersFor(options),
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) throw new ApiError(`Download failed (${response.status})`, response.status);
  return response.blob();
}

async function requestOriginal(path: string, options: RequestOptions = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: headersFor(options),
    credentials: "include",
    cache: "no-store",
  });
  if (!response.ok) throw new ApiError(`Original document could not be opened (${response.status})`, response.status);
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const encodedFilename = disposition.match(/filename\*=UTF-8''([^;]+)/i)?.[1];
  return {
    blob: await response.blob(),
    filename: encodedFilename ? decodeURIComponent(encodedFilename) : "original-document",
    contentType: response.headers.get("Content-Type")?.split(";", 1)[0] ?? "application/octet-stream",
  };
}

function record(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" ? value as Record<string, unknown> : {};
}

function normaliseInvestigation(value: unknown, workspaces: Workspace[] = []): Investigation {
  const item = record(value);
  const trace = record(item.retrieval_trace);
  const citations = Array.isArray(item.citations) ? item.citations.map((value, index) => {
    const citation = record(value);
    return {
      id: String(citation.id ?? citation.cited_content_hash ?? `citation-${index + 1}`),
      label: String(citation.label ?? citation.claim_type ?? `Citation ${index + 1}`),
      source: String(citation.source_title ?? citation.source ?? citation.source_key ?? citation.source_id),
      locator: String(citation.display_locator ?? JSON.stringify(citation.locator ?? {})),
      excerpt: String(citation.preview ?? citation.excerpt ?? ""),
      verified: citation.validation_status === "valid",
      sourceId: citation.source_id ? String(citation.source_id) : undefined,
      revisionId: citation.revision_id ? String(citation.revision_id) : undefined,
    };
  }) : [];
  const workspaceId = String(item.workspace_id ?? "");
  return {
    id: String(item.id),
    question: String(item.question),
    workspace: String(item.workspace ?? workspaces.find((workspace) => workspace.id === workspaceId)?.name ?? workspaceId),
    baseline: String(item.baseline ?? item.baseline_id),
    status: item.status === "failed" ? "failed" : item.status === "validating" ? "validating" : "complete",
    answer: String(item.answer),
    citations,
    unsupported: Boolean(item.unsupported ?? trace.unsupported),
    created: String(item.created ?? item.created_at),
    duration: String(item.duration ?? `${Number(trace.latency_ms ?? 0) / 1000} s`),
    correlationId: String(item.correlationId ?? item.correlation_id),
  };
}

export const api = {
  bootstrap: (persona: Persona) => request<Record<string, unknown>>("/bootstrap", { persona }),
  uploadSource: (file: File, persona: Persona) => {
    const body = new FormData();
    body.append("file", file);
    return request<Record<string, unknown>>("/sources/upload", {
      method: "POST", body, persona, idempotencyKey: crypto.randomUUID(),
    });
  },
  createWorkspace: (payload: Record<string, unknown>, persona: Persona) => request<Workspace>("/workspaces", {
    method: "POST", body: JSON.stringify(payload), persona, idempotencyKey: crypto.randomUUID(),
  }),
  workspaceSummary: (workspaceId: string, persona: Persona) => request<Workspace>(`/workspaces/${encodeURIComponent(workspaceId)}/summary`, { persona }),
  runAssessment: (workspaceId: string, persona: Persona) => request<Record<string, unknown>>(`/workspaces/${encodeURIComponent(workspaceId)}/assessment-runs`, {
    method: "POST", body: JSON.stringify({}), persona, idempotencyKey: crypto.randomUUID(),
  }),
  createInvestigation: (question: string, workspaceId: string, persona: Persona) => request<Record<string, unknown>>("/investigations", {
    method: "POST", body: JSON.stringify({ question, workspace_id: workspaceId }), persona,
  }).then((item) => normaliseInvestigation(item)),
  graphNeighbourhood: (startType: "source" | "revision" | "claim", startId: string, hops: number, direction: "out" | "in" | "both", persona: Persona) => {
    const params = new URLSearchParams({ start_type: startType, start_id: startId, hops: String(hops), direction });
    return request<GraphNeighbourhood>(`/graph/neighbourhood?${params}`, { persona });
  },
  originalRevision: (revisionId: string, persona: Persona) => requestOriginal(
    `/revisions/${encodeURIComponent(revisionId)}/original`,
    { persona },
  ),
  approveReport: (reportId: string, comment: string, persona: Persona) => request<Record<string, unknown>>(`/reports/${encodeURIComponent(reportId)}/approve`, {
    method: "POST", body: JSON.stringify({ comment }), persona,
  }),
  downloadReport: (reportId: string, kind: "download" | "evidence-pack", persona: Persona) => requestBlob(
    `/reports/${encodeURIComponent(reportId)}/${kind}`,
    { persona },
  ),
  adminTenants: (persona: Persona) => request<AdminTenant[]>("/admin/contexts/tenants", { persona }),
  enterAdminContext: (tenantId: string, reason: string, persona: Persona) => request<AdminContext>("/admin/contexts", {
    method: "POST", body: JSON.stringify({ tenant_id: tenantId, reason }), persona,
  }),
  exitAdminContext: (persona: Persona) => request<void>("/admin/contexts/exit", { method: "POST", persona }),
};

export async function openOriginalRevision(revisionId: string, persona: Persona): Promise<void> {
  const opened = window.open("about:blank", "_blank");
  if (opened) opened.opener = null;
  try {
    const { blob, filename, contentType } = await api.originalRevision(revisionId, persona);
    const url = URL.createObjectURL(blob);
    const viewable = contentType === "application/pdf"
      || contentType === "application/json"
      || contentType.startsWith("text/")
      || contentType.startsWith("image/");
    if (opened && viewable) {
      opened.document.title = filename;
      opened.document.body.style.margin = "0";
      const frame = opened.document.createElement("iframe");
      frame.title = filename;
      frame.src = url;
      frame.style.width = "100vw";
      frame.style.height = "100vh";
      frame.style.border = "0";
      opened.document.body.appendChild(frame);
    } else {
      opened?.close();
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
    }
    window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
  } catch (error) {
    opened?.close();
    throw error;
  }
}

export type ResourceResult<T> = { data: T; mode: "live" | "unavailable"; error?: string; correlationId?: string };

export async function loadResources(persona: Persona): Promise<ResourceResult<HomeSummary>> {
  if (persona.isGlobalAdmin && !readAdminContext()) {
    return { data: EMPTY_HOME, mode: "live" };
  }
  try {
    const bootstrap = await api.bootstrap(persona);
    const value = bootstrap.homepage;
    if (!value || typeof value !== "object") throw new ApiError("Bootstrap did not include the homepage read model", 502);
    const home = value as HomeSummary;
    if (![home.queue, home.sources, home.workspaces, home.investigations, home.reports].every(Array.isArray)) {
      throw new ApiError("Homepage read model is incomplete", 502);
    }
    return {
      data: {
        ...home,
        investigations: home.investigations.map((item) => normaliseInvestigation(item, home.workspaces)),
      },
      mode: "live",
    };
  } catch (error) {
    const apiError = error instanceof ApiError ? error : undefined;
    return {
      data: EMPTY_HOME,
      mode: "unavailable",
      error: error instanceof Error ? error.message : "The governed-evidence API is unavailable.",
      correlationId: apiError?.correlationId,
    };
  }
}
