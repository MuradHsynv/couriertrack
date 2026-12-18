import { test, expect } from "@playwright/test";

test.use({ trace: "off" });
test("staff sign in and logout close both paths to private orders", async ({
  page,
}) => {
  test.skip(
    !process.env.CT_AUTH_TEST_LOGIN,
    "Requires disposable secure stack",
  );
  if (
    process.env.CT_DISPOSABLE_DB !== "yes" ||
    !process.env.CT_AUTH_TEST_PASSWORD
  )
    throw new Error("Missing disposable staff identity");
  await page.goto("/#/orders");
  await expect(
    page.getByRole("heading", { name: "Staff sign in" }),
  ).toBeVisible();
  for (const path of [
    "/orders",
    "/api/v1/orders",
    "/api/v1/operations/orders",
    "/operations/stops",
  ]) {
    expect((await page.request.get(path)).status()).toBe(401);
  }
  await page.getByLabel("Username").fill(process.env.CT_AUTH_TEST_LOGIN!);
  await page
    .getByLabel("Password", { exact: true })
    .fill(process.env.CT_AUTH_TEST_PASSWORD);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Orders" })).toBeVisible();
  expect((await page.request.get("/api/v1/orders")).status()).toBe(200);
  expect((await page.request.get("/orders")).status()).toBe(200);
  await page.getByRole("link", { name: "Track parcel" }).click();
  await expect(page.getByRole("navigation")).toBeVisible();
  await page.route("**/api/v1/track/CT-ABC123", (route) =>
    route.fulfill({
      json: { reference: "CT-ABC123", status: "ASSIGNED", events: [] },
    }),
  );
  await page.getByLabel("Tracking reference").fill("CT-ABC123");
  await page.getByRole("button", { name: "Track parcel", exact: true }).click();
  await page.evaluate(() =>
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: async (value: string) => {
          document.body.dataset.copied = value;
        },
      },
    }),
  );
  await page.getByRole("button", { name: "Copy public link" }).click();
  await expect(page.getByText("Tracking link copied.")).toBeVisible();
  expect(await page.locator("body").getAttribute("data-copied")).toBe(
    new URL("/#/track?ref=CT-ABC123", page.url()).href,
  );
  await expect(
    page.getByRole("heading", { name: "Track parcel" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Orders", exact: true }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(
    page.getByRole("heading", { name: "Staff sign in" }),
  ).toBeVisible();
  expect((await page.request.get("/orders")).status()).toBe(401);
  await page.getByRole("link", { name: /Track a parcel/ }).click();
  await expect(
    page.getByRole("heading", { name: "Track parcel" }),
  ).toBeVisible();
});
