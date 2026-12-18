import { expect, orders, test } from "./helpers";

test("map requires opt-in, plans temporary pins and cleans up on navigation", async ({ page, network }) => {
  await page.goto("/#/map");
  await expect(page.getByText(/Loading map tiles contacts OpenStreetMap/)).toBeVisible();
  await expect(page.getByRole("checkbox", { name: /CT-000001/ })).toBeVisible();
  expect(network.tiles).toHaveLength(0);
  await page.getByRole("button", { name: "Load map" }).click();
  const map = page.getByLabel("Interactive map of Baku");
  await expect(map).toBeVisible();
  await expect.poll(() => network.tiles.length).toBeGreaterThan(0);
  await expect(map.locator("img.leaflet-tile").first()).toHaveAttribute("referrerpolicy", "origin");

  await page.getByRole("checkbox", { name: /CT-000001/ }).check();
  await page.getByRole("checkbox", { name: /CT-000002/ }).check();
  await expect(page.getByText("Place all missing next-stop pins to calculate the route.")).toBeVisible();
  await page.getByLabel("Select an order").selectOption(orders[0].id);
  await map.click({ position: { x: 180, y: 180 } });
  await expect(page.getByRole("button", { name: "Remove temporary pin" })).toBeVisible();
  await page.getByLabel("Select an order").selectOption(orders[1].id);
  await page.getByRole("button", { name: "Destination", exact: true }).click();
  await map.click({ position: { x: 250, y: 240 } });
  await expect(page.getByText(/Straight-line distance: .* km/)).toBeVisible();
  await expect(page.locator(".route-result li")).toHaveCount(2);
  await expect(map.locator("path[stroke-dasharray]")).toHaveCount(1);
  await page.getByRole("button", { name: "Remove temporary pin" }).click();
  await expect(page.locator(".route-result")).toHaveCount(0);
  await expect(page.getByText("Place all missing next-stop pins to calculate the route.")).toBeVisible();
  await map.click({ position: { x: 250, y: 240 } });
  await expect(page.getByText(/Straight-line distance: .* km/)).toBeVisible();

  await page.getByRole("link", { name: "Orders", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Orders", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Dispatch map" }).click();
  await expect(page.getByRole("button", { name: "Load map" })).toBeVisible();
  await expect(page.getByRole("checkbox", { name: /CT-000001/ })).not.toBeChecked();
  await page.getByLabel("Select an order").selectOption(orders[0].id);
  await expect(page.getByText("No temporary pin placed.")).toBeVisible();
  await expect(page.locator(".route-result")).toHaveCount(0);
});

test("tile load failure is reported without contacting OpenStreetMap", async ({ page, network }) => {
  network.failTiles = true;
  await page.goto("/#/map");
  expect(network.tiles).toHaveLength(0);
  await page.getByRole("button", { name: "Load map" }).click();
  await expect(page.getByText("Map tiles could not be loaded. Check your internet connection.")).toBeVisible();
  expect(network.tiles.length).toBeGreaterThan(0);
  await page.getByRole("link", { name: "Orders", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Orders", exact: true })).toBeVisible();
});