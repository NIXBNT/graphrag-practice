import { describe, expect, it } from "vitest";
import { investigations, personas, sources, workspaces } from "@/lib/demo-data";

describe("seeded governed-evidence views", () => {
  it("identifies the global platform operator correctly", () => {
    const admin = personas.find((persona) => persona.id === "admin");
    expect(admin).toMatchObject({ name: "Nicholas Welch", initials: "NW", isGlobalAdmin: true });
  });

  it("keeps demo viewers read-only except for investigations", () => {
    const viewer = personas.find((persona) => persona.id === "viewer");
    expect(viewer?.capabilities).toContain("investigation:create");
    expect(viewer?.capabilities).toContain("evidence:view");
    expect(viewer?.capabilities).not.toContain("evidence:upload");
    expect(viewer?.capabilities).not.toContain("assessment:run");
    expect(viewer?.capabilities).not.toContain("report:approve");
    expect(viewer?.capabilities).not.toContain("tenant:admin");
  });

  it("covers every supported ingestion format", () => {
    expect(new Set(sources.map((source) => source.format))).toEqual(new Set(["PDF", "DOCX", "XLSX", "CSV", "JSON", "EML"]));
  });

  it("pins every workspace to a baseline and published template version", () => {
    expect(workspaces.every((workspace) => workspace.baselineVersion.startsWith("v") && workspace.templateVersion.startsWith("v"))).toBe(true);
  });

  it("provides resolvable seeded citations and explicit unsupported warnings", () => {
    const response = investigations[0];
    expect(response.citations.length).toBeGreaterThan(0);
    expect(response.citations.every((citation) => citation.source && citation.locator && citation.excerpt && citation.verified)).toBe(true);
    expect(response.unsupported).toBe(true);
  });
});
