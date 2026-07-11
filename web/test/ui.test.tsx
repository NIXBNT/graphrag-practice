import { render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it } from "vitest";
import { StatusBadge } from "@/components/ui";

describe("StatusBadge", () => {
  it("renders a readable status rather than relying on colour", () => {
    render(<StatusBadge status="in_review" />);
    expect(screen.getByText("in review")).toBeVisible();
  });
});
