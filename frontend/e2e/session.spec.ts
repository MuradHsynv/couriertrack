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
