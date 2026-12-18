import { test, expect } from "@playwright/test";
test("switches languages without clearing the reference or requesting private data", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 760 });
  const calls: string[] = [];
  await page.route("**/api/v1/**", (route) => {
    calls.push(new URL(route.request().url()).pathname);
    return route.fulfill({
      json: {
        reference: "CT-ABC123",
        status: "IN_TRANSIT",
        events: [{ to_status: "IN_TRANSIT", at: "2026-12-18T08:15:00Z" }],
      },
    });
  });
  await page.goto("/#/track");
  await page.getByLabel("Tracking reference").fill("CT-ABC123");
  await page.getByLabel("Language").selectOption("az");
  await expect(page.getByLabel("İzləmə kodu")).toHaveValue("CT-ABC123");
  await page.getByRole("button", { name: "Bağlamanı izlə" }).click();
  await expect(page.getByText("Bağlamanız yoldadır.")).toBeVisible();
  await page.getByLabel("Dil", { exact: true }).selectOption("ru");
  await expect(page.locator(".timeline strong")).toHaveText("В пути");
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  expect(calls).toEqual(["/api/v1/track/CT-ABC123"]);
  await page.reload();
  await expect(page.getByText("Ваша посылка в пути.")).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(360);
  await page.getByLabel("Язык").selectOption("en");
  await expect(page.getByText("Your parcel is on its way.")).toBeVisible();
});
test("changing language preserves order filters and the active route", async ({
  page,
}) => {
  await page.route("**/api/v1/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    return route.fulfill({
      json: path.endsWith("/auth/me")
        ? { role: "dispatcher", login: "QA", id: "1" }
        : path.includes("operations/orders")
          ? { total: 0, items: [], status_counts: {} }
          : [],
    });
  });
  await page.goto("/#/orders");
  await page
    .getByRole("combobox", { name: "Status" })
    .selectOption("DELIVERED");
  await page.getByLabel("Language").selectOption("az");
  await expect(page.getByRole("heading", { name: "Sifarişlər" })).toBeVisible();
  await expect(page.getByRole("combobox", { name: "Status" })).toHaveValue(
    "DELIVERED",
  );
  await page.getByLabel("Dil", { exact: true }).selectOption("ru");
  await expect(page.getByLabel("Статус", { exact: true })).toHaveValue(
    "DELIVERED",
  );
  await expect(page.getByRole("link", { name: "Курьеры" })).toBeVisible();
  await expect(page).toHaveURL(/#\/orders$/);
});
