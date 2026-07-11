import { expect, test } from "@playwright/test";

test("home and persona routes retain the mock-data classification", async ({ page }) => {
  for (const path of ["/", "/evidence", "/workspaces", "/reviews", "/investigations", "/reports"]) {
    await page.goto(path);
    await expect(page.getByText(/MOCK DATA \/ NON-PRODUCTION/i).first()).toBeVisible();
  }
});

test("generated evidence drives workspaces, results, investigations and reports", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Seeded identity").selectOption("assessor");
  await expect(page.getByText("Live API")).toBeVisible();
  await expect(page.getByText("API unavailable")).toHaveCount(0);
  await expect(page.getByText("Equipment Calibration Governance").first()).toBeVisible();

  await page.goto("/evidence");
  await expect(page.getByText("calibration-register.xlsx").first()).toBeVisible();
  await expect(page.getByText("assays.json").first()).toBeVisible();

  await page.goto("/workspaces");
  await page.getByRole("link", { name: /Review report approval/ }).first().click();
  await page.getByRole("button", { name: "results" }).click();
  await expect(page.getByText("Calibration gap found for INST-007.")).toBeVisible();
  await expect(page.getByText("equipment-calibration", { exact: true })).toBeVisible();

  await page.goto("/reviews");
  await expect(page.getByText("Equipment Calibration").first()).toBeVisible();

  await page.goto("/investigations");
  await expect(page.getByText("Which instrument has a calibration gap?").first()).toBeVisible();

  await page.goto("/reports");
  await expect(page.getByText("Equipment Calibration Governance Assessment Report").first()).toBeVisible();
});
