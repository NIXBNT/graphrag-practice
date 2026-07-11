import { afterEach, describe, expect, it, vi } from "vitest";
import { EMPTY_HOME, loadResources } from "@/lib/api";
import { personas } from "@/lib/demo-data";

const assessor = personas.find((persona) => persona.id === "assessor")!;

function response(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

describe("API-backed application read model", () => {
  afterEach(() => vi.restoreAllMocks());

  it("keeps local demo viewers read-only except for investigations", () => {
    const viewer = personas.find((persona) => persona.id === "viewer");
    expect(viewer?.capabilities).toEqual(["evidence:view", "investigation:create"]);
  });

  it("uses an empty successful read model without substituting display fixtures", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(response({ homepage: EMPTY_HOME }));
    const result = await loadResources(assessor);
    expect(result.mode).toBe("live");
    expect(result.data).toEqual(EMPTY_HOME);
  });

  it("fails visibly and still substitutes no resources when bootstrap is unavailable", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(response({ error: { code: "offline", message: "offline" } }, 503));
    const result = await loadResources(assessor);
    expect(result.mode).toBe("unavailable");
    expect(result.data).toEqual(EMPTY_HOME);
    expect(result.error).toBe("offline");
  });
});
