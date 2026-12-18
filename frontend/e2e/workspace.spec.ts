import { test, expect } from "@playwright/test";

test.beforeEach(async () => {
  if (!process.env.CT_TEST_URL || process.env.CT_DISPOSABLE_DB !== "yes") {
    throw new Error(
      "Use CT_TEST_URL and CT_DISPOSABLE_DB=yes only for a disposable test stack.",
    );
  }
});
test("dispatcher completes delivery and the customer only requests a public timeline", async ({
  page,
  browser,
  baseURL,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error" || m.type() === "warning") errors.push(m.text());
  });
  const key = Date.now().toString().slice(-7);
  const driver = "Courier " + key,
    name = "Recipient " + key;
  await page.goto("/");
  await expect(page).toHaveTitle("CourierTrack");
  await expect(page.getByRole("heading", { name: "Orders" })).toBeVisible();
  await page.getByRole("link", { name: "Couriers" }).click();
  await page.getByRole("button", { name: "New courier" }).click();
  await page.getByLabel("Full name").fill(driver);
  await page.getByLabel("Phone number").fill("+99450" + key);
  await page.getByRole("button", { name: "Add courier" }).click();
  await expect(page.getByText(driver, { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Orders" }).click();
  await page.getByRole("button", { name: "New order" }).click();
  await page.getByLabel("Recipient name").fill(name);
  await page.getByLabel("Pickup address").fill("28 May, Baku");
  await page.getByLabel("Delivery address").fill("Sahil, Baku");
  await page.getByRole("button", { name: "Create order" }).click();
  const row = page.getByRole("row").filter({ hasText: name });
  await expect(row).toBeVisible();
  const ref = await row.getByRole("button").innerText();
  await page.getByRole("searchbox").fill(name);
  await expect(page.getByText("Showing 1–1 of 1 orders")).toBeVisible();
  await row.getByRole("button").click();
  const dialog = page.getByRole("dialog");
  await dialog
    .getByLabel("Assign to")
    .selectOption({ label: driver + " · +99450" + key });
  for (const step of [
    "Assign courier",
    "Confirm pickup",
    "Start delivery",
    "Mark delivered",
    "Confirm · Mark delivered",
  ]) {
    await dialog.getByRole("button", { name: step, exact: true }).click();
  }
  await expect(dialog.locator(".badge")).toHaveText("Delivered");
  await expect(dialog.getByRole("listitem")).toHaveCount(5);
  await dialog.getByRole("button", { name: "Close" }).click();
  await page.getByRole("switch").click();
  await expect(page.getByRole("switch")).toBeChecked();
  expect(errors).toEqual([]);
  const publicPage = await browser.newPage({
    baseURL,
    viewport: { width: 390, height: 844 },
  });
  const paths: string[] = [];
  publicPage.on("request", (req) => {
    if (req.url().includes("/api/")) paths.push(new URL(req.url()).pathname);
  });
  await publicPage.goto("/#/track");
  await publicPage.getByLabel("Tracking reference").fill(ref);
  await publicPage
    .getByRole("button", { name: "Track parcel", exact: true })
    .click();
  await expect(
    publicPage.getByText("Your parcel has been delivered."),
  ).toBeVisible();
  await expect(publicPage.getByRole("listitem")).toHaveCount(5);
  await expect(publicPage.locator("body")).not.toContainText(name);
  expect(paths).toEqual(["/api/v1/track/" + ref]);
  expect(
    await publicPage.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await publicPage.close();
});
test("mobile drawer and order form are usable", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#/orders");
  await expect(page.getByText("Loading orders…")).toHaveCount(0);
  await page.getByRole("button", { name: "New order" }).click();
  await expect(page.getByLabel("Recipient name")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await page.getByRole("link", { name: "Couriers" }).click();
  await expect(page.getByRole("heading", { name: "Couriers" })).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
