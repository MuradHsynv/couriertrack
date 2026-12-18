import { expect, test } from "@playwright/test";

test("leaving the dispatch map immediately after planning a route is safe", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.stack ?? error.message));
  const items = ["1", "2"].map((id) => ({
    id,
    reference: "CT-BAK23" + id,
    recipient_name: "Demo",
    pickup_address: "Origin",
    dropoff_address: "Destination",
    status: "IN_TRANSIT",
    courier_id: null,
  }));
  const responses: Record<string, unknown> = {
    "/api/v1/auth/me": { id: "1", login: "test", role: "admin", active: true },
    "/api/v1/operations/orders": {
      items,
      total: items.length,
      status_counts: { IN_TRANSIT: items.length },
    },
    "/api/v1/operations/stops": {
      "1": [
        { kind: "pickup", latitude: 40.39, longitude: 49.813, revision: 1 },
        { kind: "dropoff", latitude: 40.378, longitude: 49.85, revision: 1 },
      ],
      "2": [
        { kind: "pickup", latitude: 40.4, longitude: 49.89, revision: 1 },
        { kind: "dropoff", latitude: 40.385, longitude: 49.865, revision: 1 },
      ],
    },
  };
  await page.route("**/api/v1/**", (route) =>
    route.fulfill({
      json: responses[new URL(route.request().url()).pathname] ?? [],
    }),
  );
  await page.route("https://tile.openstreetmap.org/**", (route) =>
    route.fulfill({
      body: "<svg xmlns='http://www.w3.org/2000/svg'/>",
      contentType: "image/svg+xml",
    }),
  );
  await page.goto("/#/map");
  await page.getByText(/Plan stop sequence · 2 pinned/).click();
  await expect(page.getByText(/shortest straight-line/)).toBeVisible();
  await page.getByRole("link", { name: "Notifications" }).click();
  await expect(
    page.getByRole("heading", { name: "Notifications" }),
  ).toBeVisible();
  // Allow Leaflet's 250 ms zoom fallback to fire after unmount.
  await page.waitForTimeout(400);
  expect(errors).toEqual([]);
});
