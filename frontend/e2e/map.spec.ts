import { test, expect } from "@playwright/test";
test("pins survive a refresh, stale edits are blocked and a tile outage allows manual entry", async ({
  page,
  request,
}) => {
  if (!process.env.CT_TEST_URL || process.env.CT_DISPOSABLE_DB !== "yes")
    throw new Error("Run on the isolated stack only");
  const created = await request.post("/api/v1/orders", {
    data: {
      pickup_address: "Test origin",
      dropoff_address: "Test destination",
      recipient_name: "Map QA",
    },
  });
  expect(created.status()).toBe(201);
  const order = await created.json();
  await page.route("https://tile.openstreetmap.org/**", (route) =>
    route.abort(),
  );
  await page.goto("/#/map");
  await expect(page.getByText(/Map tiles unavailable/)).toBeVisible();
  await page.getByLabel("Selected order").selectOption(order.id);
  await expect(page.getByLabel("Latitude")).toBeEnabled();
  await page.locator(".mapCanvas").click({ position: { x: 160, y: 140 } });
  await expect(page.getByLabel("Latitude")).not.toHaveValue("");
  await page.getByLabel("Latitude").fill("40.385");
  await page.getByLabel("Longitude").fill("49.845");
  await page.getByRole("button", { name: "Save pin" }).click();
  await expect(page.getByText("Pickup saved.")).toBeVisible();
  await page.reload();
  await page.getByLabel("Selected order").selectOption(order.id);
  await expect(page.getByLabel("Longitude")).toHaveValue("49.845");
  await page.getByLabel("Longitude").fill("49.89");
  const conflict = await request.put(
    "/api/v1/orders/" + order.id + "/stops/pickup",
    { data: { latitude: 40.38, longitude: 49.85, expected_revision: 1 } },
  );
  expect(conflict.ok()).toBeTruthy();
  await page.getByRole("button", { name: "Save pin" }).click();
  await expect(page.getByText(/This pin changed/)).toBeVisible();
  await page.getByRole("button", { name: "Retry", exact: true }).click();
  await expect(page.getByLabel("Longitude")).toHaveValue("49.85");
  await page.getByRole("button", { name: "Destination", exact: true }).click();
  await expect(page.getByText("Test destination")).toBeVisible();
  await page.getByRole("button", { name: "Open order" }).click();
  await expect(
    page.getByRole("dialog").getByText(order.reference),
  ).toBeVisible();
});
