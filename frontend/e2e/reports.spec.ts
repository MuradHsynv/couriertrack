import { test, expect } from "@playwright/test";
test.use({ trace: "off" });
test("staff report reflects delivery data on mobile and desktop", async ({
  page,
}) => {
  test.skip(!process.env.CT_REPORTS, "Service stack only");
  if (process.env.CT_DISPOSABLE_DB !== "yes")
    throw Error("Test project required");
  const result = await page.request.post("/api/v1/auth/login", {
    headers: { "X-CT-Request": "1" },
    data: {
      login: process.env.CT_AUTH_TEST_LOGIN,
      password: process.env.CT_AUTH_TEST_PASSWORD,
    },
  });
  expect(result.ok()).toBeTruthy();
  const orders = await (
    await page.request.get("/api/v1/operations/orders?limit=1")
  ).json();
  await page.goto("/#/orders");
  await page.getByRole("link", { name: "Reports", exact: true }).click();
  await expect(page.getByRole("article").first()).toContainText(
    orders.total + " orders",
  );
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 850 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
  }
});
