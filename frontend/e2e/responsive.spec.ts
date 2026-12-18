import { expect, test } from "./helpers";

test("desktop dark mode, keyboard access and density preference", async ({ page }) => {
  await page.goto("/#/orders");
  await expect(page.getByLabel("Table density")).toBeVisible();
  const dark = page.getByRole("switch", { name: "Dark mode" });
  await dark.focus();
  await page.keyboard.press("Space");
  await expect(dark).toHaveAttribute("aria-checked", "true");
  await expect(page.locator(".app")).toHaveClass(/\bdark\b/);
  await page.getByLabel("Table density").selectOption("compact");
  await expect(page.locator(".orders-table")).toHaveClass(/orders-table--compact/);
  await page.reload();
  await expect(page.getByRole("switch", { name: "Dark mode" })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByLabel("Table density")).toHaveValue("compact");
  await page.getByRole("button", { name: "Export CSV" }).click();
  await expect(page.getByRole("dialog", { name: "Export orders" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
});

test("mobile navigation opens and closes with Escape without horizontal page overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/#/orders");
  await expect(page.getByRole("heading", { name: "Orders", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await expect(page.locator(".app")).toHaveClass(/\bexpanded\b/);
  await page.keyboard.press("Escape");
  await expect(page.locator(".app")).not.toHaveClass(/\bexpanded\b/);
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await page.getByRole("link", { name: "Track parcel", exact: true }).click();
  await expect(page.getByLabel("Tracking reference")).toBeVisible();
  await expect(page.locator(".app")).not.toHaveClass(/\bexpanded\b/);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});