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

  it("normalises bootstrap investigation citations before opening a recent response", async () => {
    const investigation = {
      id: "response-1",
      question: "Was approval timely?",
      workspace: "Approval Timing Review",
      baseline: "Pinned baseline (2 revisions)",
      status: "complete",
      answer: "Approval preceded release.",
      citations: [{
        cited_content_hash: "sha256:citation",
        claim_type: "approval",
        source_title: "Approval record",
        locator: { page: 2, paragraph: 4 },
        preview: "Approved before release",
        validation_status: "valid",
      }],
      unsupported: false,
      created: "2026-07-11T10:00:00Z",
      duration: "0.25 s",
      correlationId: "correlation-1",
    };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(response({
      homepage: { ...EMPTY_HOME, investigations: [investigation] },
    }));

    const result = await loadResources(assessor);

    expect(result.data.investigations[0].citations[0]).toEqual({
      id: "sha256:citation",
      label: "approval",
      source: "Approval record",
      locator: JSON.stringify({ page: 2, paragraph: 4 }),
      excerpt: "Approved before release",
      verified: true,
      sourceId: undefined,
      revisionId: undefined,
    });
  });

  it("fails visibly and still substitutes no resources when bootstrap is unavailable", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(response({ error: { code: "offline", message: "offline" } }, 503));
    const result = await loadResources(assessor);
    expect(result.mode).toBe("unavailable");
    expect(result.data).toEqual(EMPTY_HOME);
    expect(result.error).toBe("offline");
  });
});
