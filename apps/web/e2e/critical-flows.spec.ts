import { expect, test } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const password = process.env.DEMO_PASSWORD ?? "RelayForge-Demo-Only-1";
const fixtures = path.join(path.dirname(fileURLToPath(import.meta.url)), "fixtures");

async function login(page: import("@playwright/test").Page, email: string) {
  await page.goto("/login");
  await page.getByTestId("login-email").fill(email);
  await page.getByTestId("login-password").fill(password);
  await page.getByTestId("login-submit").click();
  await expect(page.getByRole("heading", { name: "Operations overview" })).toBeVisible();
}

test("login and organization switching", async ({ page }) => {
  await login(page, "victor.l@example.com");
  const switcher = page.getByTestId("organization-switcher");
  await expect(switcher).toBeVisible();
  await switcher.selectOption({ label: "Meridian Logistics" });
  await expect(switcher).toHaveValue(/.+/);
  await switcher.selectOption({ label: "Northstar Software" });
  await expect(page.getByText("Northstar Software. Figures")).toBeVisible();
});

test("viewer cannot submit tickets", async ({ page }) => {
  await login(page, "george.a@example.org");
  await page.goto("/tickets");
  await page.getByTestId("ticket-id").fill("NS-1001");
  await page.getByTestId("source-event-id").fill(`evt-viewer-${Date.now()}`);
  await page.getByTestId("submit-ticket-event").click();
  await expect(page.getByText(/permission|Unable to submit/i)).toBeVisible();
});

test("northstar ticket submission, monitoring, approval, and rejection", async ({ page }) => {
  const eventId = `evt-e2e-${Date.now()}`;
  await login(page, "olivia.t@example.org");
  await page.goto("/tickets");
  await page.getByTestId("ticket-id").fill("NS-1001");
  await page.getByTestId("source-event-id").fill(eventId);
  await page.getByTestId("submit-ticket-event").click();
  await expect(page.getByText("Event persisted and queued.")).toBeVisible();
  await page.goto("/executions");
  await expect(page.getByText(/waiting_approval|running|succeeded|scheduled/i).first()).toBeVisible({ timeout: 45_000 });
  await page.goto("/approvals");
  const approveRow = page.locator("tr", { hasText: "ticket:NS-1001" }).filter({ hasText: "pending" }).first();
  await expect(approveRow).toBeVisible({ timeout: 45_000 });
  await approveRow.getByTestId("approval-link").click();
  await page.getByTestId("approve-action").click();
  await expect(page.getByText(/approved|succeeded/i)).toBeVisible();

  const rejectEvent = `evt-e2e-reject-${Date.now()}`;
  await page.goto("/tickets");
  await page.getByTestId("ticket-id").fill("NS-1002");
  await page.getByTestId("source-event-id").fill(rejectEvent);
  await page.getByTestId("submit-ticket-event").click();
  await page.goto("/approvals");
  const rejectRow = page.locator("tr", { hasText: "ticket:NS-1002" }).filter({ hasText: "pending" }).first();
  await expect(rejectRow).toBeVisible({ timeout: 45_000 });
  await rejectRow.getByTestId("approval-link").click();
  await page.getByTestId("reject-action").click();
  await expect(page.getByText(/rejected/i)).toBeVisible();
});

test("integration configuration, connection testing, csv import, and sync monitoring", async ({ page }) => {
  await login(page, "olivia.t@example.org");
  await page.goto("/integrations");
  await expect(page.getByTestId("connector-catalog")).toBeVisible();
  await page.getByTestId("integration-name").fill(`Fixture REST ${Date.now()}`);
  await page.getByTestId("connector-type").selectOption("rest");
  await page.getByTestId("integration-base-url").fill("http://simulations:8090/rest");
  await page.getByTestId("create-integration").click();
  await expect(page.getByTestId("integration-message")).toContainText(/Created|Status/i);
  await page.getByTestId("test-connection").first().click();
  await expect(page.getByTestId("integration-message")).toContainText(/Connection test/i);

  await page.getByTestId("integration-name").fill(`CSV ${Date.now()}`);
  await page.getByTestId("connector-type").selectOption("csv");
  await page.getByTestId("create-integration").click();
  await expect(page.getByTestId("csv-file")).toBeVisible();
  await page.getByTestId("csv-file").setInputFiles(path.join(fixtures, "tickets.csv"));
  await expect(page.getByTestId("integration-message")).toContainText(/CSV preview/i);
  await page.getByTestId("test-connection").first().click();
  await page.getByTestId("enable-integration").first().click();
  await page.getByTestId("sync-integration").first().click();
  await expect(page.getByTestId("sync-job").first()).toBeVisible({ timeout: 45_000 });
});
