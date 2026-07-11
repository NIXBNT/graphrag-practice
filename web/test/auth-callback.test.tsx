import { render, screen, waitFor } from "@testing-library/react";
import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import CognitoCallbackPage from "@/app/auth/callback/page";

const { replace } = vi.hoisted(() => ({ replace: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace }),
}));

describe("CognitoCallbackPage", () => {
  beforeEach(() => replace.mockClear());

  it("replaces the one-time callback URL with the application home", async () => {
    render(<CognitoCallbackPage />);

    expect(screen.getByRole("heading", { name: "Sign in complete" })).toBeVisible();
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/"));
    expect(replace).toHaveBeenCalledTimes(1);
  });
});
