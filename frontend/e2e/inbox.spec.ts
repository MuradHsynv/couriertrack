import { test, expect } from "@playwright/test";

test.use({ trace: "off" });
test("dispatch can open a new notification and persist a read receipt", async ({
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
    throw Error("Missing test identity");
  const headers = { "X-CT-Request": "1" };
  const login = await page.request.post("/api/v1/auth/login", {
    headers,
    data: {
      login: process.env.CT_AUTH_TEST_LOGIN,
      password: process.env.CT_AUTH_TEST_PASSWORD,
    },
  });
  expect(login.status()).toBe(200);
  const response = await page.request.post("/api/v1/orders", {
    headers,
    data: {
      recipient_name: "Inbox test",
      pickup_address: "Demo A",
      dropoff_address: "Demo B",
    },
  });
  expect(response.ok()).toBeTruthy();
  const order = await response.json();
  const notices = await (
    await page.request.get("/api/v1/notifications")
  ).json();
  const event = notices.find(
    (n: { order_id: string }) => n.order_id === order.id,
  );
  await page.goto("/#/notifications");
  await page.getByRole("button", { name: "Unread", exact: true }).click();
  const row = page
    .getByRole("listitem")
    .filter({ hasText: "Update #" + event.event_id + " " });
  await row.getByRole("button", { name: "View order" }).click();
  await expect(page.getByRole("dialog")).toContainText(order.reference);
  await page.getByRole("button", { name: "Close", exact: true }).click();
  await row.getByRole("button", { name: "Mark read" }).click();
  await expect(row).toHaveCount(0);
  await page.reload();
  await expect(row).toContainText("Read");
  await expect(row.getByRole("button", { name: "Mark read" })).toHaveCount(0);
});
