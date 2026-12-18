import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test.use({ trace: "off" });
test("location sharing is opt-in and end shift removes the point", async ({
  page,
  context,
  request,
}) => {
  test.skip(!process.env.CT_AUTH_TEST_LOGIN, "Secure stack only");
  if (process.env.CT_DISPOSABLE_DB !== "yes")
    throw Error("Disposable identity required");
  const headers = { "X-CT-Request": "1" };
  async function post(path: string, data: object) {
    const r = await request.post("/api/v1/" + path, { headers, data });
    expect(r.ok()).toBeTruthy();
    return r.json();
  }
  await post("auth/login", {
    login: process.env.CT_AUTH_TEST_LOGIN,
    password: process.env.CT_AUTH_TEST_PASSWORD,
  });
  const courier = await post("couriers", {
    name: "Location test",
    phone: "000000",
  });
  const username = "gps_" + randomUUID().slice(0, 8);
  const password = randomUUID();
  await post("auth/users", {
    login: username,
    password,
    role: "courier",
    courier_id: courier.id,
  });
  await context.setGeolocation({
    latitude: 40.381,
    longitude: 49.844,
    accuracy: 8,
  });
  await context.grantPermissions(["geolocation"]);
  await page.goto("/");
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByRole("button", { name: "Start shift" }).click();
  await expect(page.getByText("On shift", { exact: true })).toBeVisible();
  const driver = async () =>
    (await (await request.get("/api/v1/operations/locations")).json()).find(
      (s: { courier_id: string }) => s.courier_id === courier.id,
    );
  expect((await driver()).latitude).toBeNull();
  await page.getByRole("button", { name: "Share location" }).click();
  await expect(page.getByText(/Location shared/)).toBeVisible();
  expect((await driver()).latitude).toBe(40.381);
  await page.getByRole("button", { name: "End shift" }).click();
  await expect(page.getByText(/Shift ended/)).toBeVisible();
  expect(await driver()).toBeUndefined();
});
