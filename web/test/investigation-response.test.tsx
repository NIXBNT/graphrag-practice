import { render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";
import { InvestigationResponse } from "@/app/investigations/investigation-response";
import type { Investigation } from "@/lib/types";

vi.mock("@/lib/app-context", () => ({
  useApp: () => ({ persona: { id: "assessor", capabilities: [] } }),
}));

function investigation(id: string, source: string): Investigation {
  return {
    id,
    question: `Question ${id}`,
    workspace: `Workspace ${id}`,
    baseline: "Pinned baseline",
    status: "complete",
    answer: `Answer ${id}`,
    citations: [{
      id: `citation-${id}`,
      label: `Citation ${id}`,
      source,
      locator: `page ${id}`,
      excerpt: `Excerpt ${id}`,
      verified: true,
    }],
    unsupported: false,
    created: "2026-07-12T00:00:00Z",
    duration: "0.1 s",
    correlationId: `correlation-${id}`,
  };
}

describe("InvestigationResponse", () => {
  it("resets the citation preview when a different response is selected", () => {
    const { rerender } = render(<InvestigationResponse item={investigation("one", "approval.eml")} />);
    expect(screen.getByText("approval.eml")).toBeInTheDocument();

    rerender(<InvestigationResponse item={investigation("two", "formulations.csv")} />);

    expect(screen.queryByText("approval.eml")).not.toBeInTheDocument();
    expect(screen.getByText("formulations.csv")).toBeInTheDocument();
  });
});
