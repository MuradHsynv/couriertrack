import { expect, test } from "@playwright/test";

test("rate limited tracking gives a retry message without exposing the reference", async ({
  page,
}) => {
  await page.route("**/api/v1/track/*", (route) => route.fulfill({ status: 429 }));
  await page.goto("/#/track?ref=CT-DEMO");
  const error = page.getByRole("alert");
  await expect(error).toContainText("Wait a few seconds");
  await expect(error).not.toContainText("CT-DEMO");
});
