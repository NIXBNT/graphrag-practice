import { beforeEach, describe, expect, it, vi } from "vitest";
import { api, storeAdminContext } from "@/lib/api";
import { personas } from "@/lib/demo-data";

const operator = personas.find((persona) => persona.id === "admin")!;

function response(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: new Headers({ "X-Correlation-ID": "test-correlation" }),
    json: async () => body,
  } as Response;
}

describe("global ADMIN API context", () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.restoreAllMocks();
  });

  it("sends the distinct local global-admin identity without implicit tenant context", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(response([]));

    await api.adminTenants(operator);

    const headers = new Headers(fetchMock.mock.calls[0][1]?.headers);
    expect(headers.get("X-Global-Admin")).toBe("true");
    expect(headers.get("X-User-ID")).toBe("operator-demo");
    expect(headers.has("X-Tenant-ID")).toBe(false);
    expect(headers.has("X-Admin-Context")).toBe(false);
  });

  it("sends only the explicitly entered tenant and signed context on bypass requests", async () => {
    storeAdminContext({
      context_token: "signed-context-token",
      context_id: "context-1",
      tenant: { id: "tenant-isolation", name: "Isolation", slug: "isolation", classification: "MOCK DATA / NON-PRODUCTION" },
      reason: "Investigate isolation incident",
      expires_at: "2099-01-01T00:00:00Z",
      classification: "MOCK DATA / NON-PRODUCTION",
    });
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(response({}));

    await api.bootstrap(operator);

    const headers = new Headers(fetchMock.mock.calls[0][1]?.headers);
    expect(headers.get("X-Tenant-ID")).toBe("tenant-isolation");
    expect(headers.get("X-Admin-Context")).toBe("signed-context-token");
    expect(headers.get("X-Global-Admin")).toBe("true");
  });
});
