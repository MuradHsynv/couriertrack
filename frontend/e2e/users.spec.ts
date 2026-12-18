import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test.use({ trace: "off" });
test("admin creates a dispatcher and revokes the active session", async ({
  page,
  request,
}) => {
  test.skip(
    !process.env.CT_AUTH_TEST_LOGIN,
    "Requires an isolated authenticated environment",
  );
  if (process.env.CT_DISPOSABLE_DB !== "yes")
    throw Error("Disposable DB required");
  await page.goto("/#/orders");
  await page.getByLabel("Username").fill(process.env.CT_AUTH_TEST_LOGIN!);
  await page
    .getByLabel("Password", { exact: true })
    .fill(process.env.CT_AUTH_TEST_PASSWORD!);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByRole("link", { name: "Staff accounts" }).click();
  await page.getByRole("button", { name: "Add user" }).click();
  const role = page.getByRole("combobox", { name: "Role", exact: true });
  await expect(role).toHaveValue("dispatcher");
  await role.click();
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("Enter");
  await expect(page.getByLabel("Courier profile")).toBeVisible();
  await role.selectOption("dispatcher");
  await expect(page.getByLabel("Courier profile")).toHaveCount(0);
  const name = "dispatch_" + randomUUID().slice(0, 7);
  const password = randomUUID();
  await page.getByLabel("Username", { exact: true }).fill(name);
  await page.getByLabel("New password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  const row = page.getByRole("row").filter({ hasText: name });
  await expect(row).toBeVisible();
  const response = await request.post("/api/v1/auth/login", {
    headers: { "X-CT-Request": "1" },
    data: { login: name, password },
  });
  expect(response.ok()).toBeTruthy();
  expect((await request.get("/api/v1/auth/users")).status()).toBe(403);
  await row.getByRole("button", { name: "Disable" }).click();
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(row.getByText("Disabled", { exact: true })).toBeVisible();
  expect((await request.get("/api/v1/orders")).status()).toBe(401);
  await row.getByRole("button", { name: "Enable" }).click();
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(row.getByText("Enabled", { exact: true })).toBeVisible();
  expect((await request.get("/api/v1/orders")).status()).toBe(401);
});
