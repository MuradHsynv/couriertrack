import { test, expect } from "@playwright/test";
test("only explicitly saved references persist and no staff calls are needed", async ({
  page,
}) => {
  const paths: string[] = [];
  await page.route("**/api/v1/**", (route) => {
    paths.push(new URL(route.request().url()).pathname);
    return route.fulfill({
      json: { reference: "CT-ABC123", status: "IN_TRANSIT", events: [] },
    });
  });
  await page.goto("/#/track?ref=CT-ABC123");
  await page.getByRole("button", { name: "Save on this device" }).click();
  await page.goto("/#/track");
  await page.reload();
  await page.getByRole("link", { name: "CT-ABC123" }).click();
  await expect(page.getByText("Your parcel is on its way.")).toBeVisible();
  await page.getByRole("button", { name: "Remove CT-ABC123" }).click();
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Save on this device" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Saved parcels" }),
  ).toHaveCount(0);
  expect([...new Set(paths)]).toEqual(["/api/v1/track/CT-ABC123"]);
});
