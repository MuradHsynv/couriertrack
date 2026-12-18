import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test.use({ trace: "off", viewport: { width: 390, height: 844 } });
test("mobile courier retries an unsuccessful delivery and finishes it", async ({
  request,
  page,
}) => {
  test.skip(!process.env.CT_AUTH_TEST_LOGIN, "Secure stack only");
  if (process.env.CT_DISPOSABLE_DB !== "yes")
    throw new Error("Test identity required");
  const key = randomUUID().slice(0, 8);
  const headers = { "X-CT-Request": "1" };
  async function add(path: string, data: object) {
    const response = await request.post("/api/v1/" + path, { headers, data });
    expect(response.ok()).toBeTruthy();
    return response.json();
  }
  await add("auth/login", {
    login: process.env.CT_AUTH_TEST_LOGIN,
    password: process.env.CT_AUTH_TEST_PASSWORD,
  });
  const driver = await add("couriers", {
    name: "Demo Courier",
    phone: "0000000",
  });
  const password = randomUUID();
  await add("auth/users", {
    login: "rider" + key,
    password,
    role: "courier",
    courier_id: driver.id,
  });
  const order = await add("orders", {
    recipient_name: "Demo Recipient",
    pickup_address: "Baku, 28 May",
    dropoff_address: "Baku, Nizami 24",
  });
  await add("orders/" + order.id + "/assign", {
    courier_id: driver.id,
    expected_version: 0,
  });
  await page.goto("/#/orders");
  await page.getByLabel("Username").fill("rider" + key);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "My deliveries" }),
  ).toBeVisible();
  await expect(page.getByText(order.reference, { exact: true })).toBeVisible();
  expect((await page.request.get("/api/v1/operations/orders")).status()).toBe(
    403,
  );
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  for (const step of [
    "Confirm pickup",
    "Start delivery",
    "Record failed attempt",
    "Retry delivery",
    "Mark delivered",
  ]) {
    await page.getByRole("button", { name: step, exact: true }).click();
    if (step === "Record failed attempt")
      await page.getByLabel("Failure reason").fill("No one at home");
    await page.getByRole("button", { name: "Confirm", exact: true }).click();
    await expect(page.getByRole("dialog")).toHaveCount(0);
  }
  await page.getByRole("button", { name: "Completed" }).click();
  await expect(page.getByText(order.reference, { exact: true })).toBeVisible();
  await expect(page.getByText("Delivered", { exact: true })).toBeVisible();
});
