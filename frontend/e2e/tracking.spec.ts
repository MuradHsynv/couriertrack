import { expect, publicParcel, test } from "./helpers";

test("public tracking saves only an explicitly selected reference, survives reload and removes it", async ({ page }) => {
  await page.goto("/#/track");
  await expect(page.getByText("No saved parcels yet.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Save this parcel" })).toHaveCount(0);
  await page.getByLabel("Tracking reference").fill(publicParcel.reference);
  const responsePromise = page.waitForResponse((response) => response.url().endsWith(`/api/v1/track/${publicParcel.reference}`));
  await page.getByRole("button", { name: "Track parcel" }).click();
  const response = await responsePromise;
  expect(response.status()).toBe(200);
  expect(await response.json()).toEqual(publicParcel);
  await expect(page.getByText("Your parcel is on its way.")).toBeVisible();
  await expect(page.locator(".timeline li")).toHaveCount(2);
  expect(await page.evaluate(() => localStorage.getItem("couriertrack.saved-parcels.v1"))).toBeNull();

  await page.getByRole("button", { name: "Save this parcel" }).click();
  await expect(page.getByRole("link", { name: publicParcel.reference })).toBeVisible();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("couriertrack.saved-parcels.v1")!))).toEqual([publicParcel.reference]);
  await page.reload();
  await expect(page.getByRole("link", { name: publicParcel.reference })).toBeVisible();
  await page.getByRole("button", { name: `Remove ${publicParcel.reference} from saved parcels` }).click();
  await expect(page.getByText("No saved parcels yet.")).toBeVisible();
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("couriertrack.saved-parcels.v1")!))).toEqual([]);
  await page.reload();
  await expect(page.getByText("No saved parcels yet.")).toBeVisible();
});