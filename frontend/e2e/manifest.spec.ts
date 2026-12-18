import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("filtered export omits personal data unless chosen", async ({ page }) => {
  if (process.env.CT_DISPOSABLE_DB !== "yes" || !process.env.CT_TEST_URL)
    throw Error("Disposable test stack required");
  const name = "Preview " + Date.now();
  const res = await page.request.post("/api/v1/orders", {
    data: {
      recipient_name: name,
      pickup_address: "Point one",
      dropoff_address: "Point two",
    },
  });
  expect(res.status()).toBe(201);
  const order = await res.json();
  await page.goto("/#/orders");
  await page.getByRole("searchbox").fill(name);
  await expect(page.getByText("Showing 1–1 of 1 orders")).toBeVisible();
  for (const withAddresses of [false, true]) {
    await page.getByRole("button", { name: "Export", exact: true }).click();
    if (withAddresses)
      await page.getByLabel("CSV contents").selectOption("addresses");
    const file = page.waitForEvent("download");
    await page.getByRole("button", { name: "Download CSV" }).click();
    const text = await readFile(await (await file).path(), "utf8");
    expect(text).toContain(order.reference);
    expect(text.includes(name)).toBe(withAddresses);
    expect(text.trim().split("\r\n")).toHaveLength(2);
  }
});
