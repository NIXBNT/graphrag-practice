import { expect, test } from "@playwright/test";

test("home and persona routes retain the mock-data classification", async ({ page }) => {
  for (const path of ["/", "/evidence", "/workspaces", "/reviews", "/investigations", "/reports"]) {
    await page.goto(path);
    await expect(page.getByText(/MOCK DATA \/ NON-PRODUCTION/i).first()).toBeVisible();
  }
});

