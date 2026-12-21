import { expect, orders, test } from "./helpers";

test("AZ and RU language selection preserves active filters and persists across reload", async ({ page }) => {
  await page.goto("/#/orders");
  await expect(page.getByRole("button", { name: orders[12].reference })).toBeVisible();
  await page.getByLabel("Status", { exact: true }).selectOption("IN_TRANSIT");
  await page.getByLabel("Search reference or recipient").fill(orders[12].reference);
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.getByRole("button", { name: orders[12].reference })).toBeVisible();

  await page.getByLabel("Language").selectOption("az");
  await expect(page.locator("html")).toHaveAttribute("lang", "az");
  await expect(page.getByRole("heading", { name: "Sifarişlər" })).toBeVisible();
  await expect(page.getByLabel("Status", { exact: true })).toHaveValue("IN_TRANSIT");
  await expect(page.getByLabel("Kod və ya alıcı üzrə axtar")).toHaveValue(orders[12].reference);
  await expect(page.locator("tbody tr")).toHaveCount(1);
  expect(await page.evaluate(() => localStorage.getItem("ct.language"))).toBe("az");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "az");
  await expect(page.getByLabel("Dil", { exact: true })).toHaveValue("az");
  // Filters are session state, so restore them before testing the next language switch.
  await page.getByLabel("Status", { exact: true }).selectOption("IN_TRANSIT");
  await page.getByLabel("Kod və ya alıcı üzrə axtar").fill(orders[12].reference);
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.getByRole("button", { name: orders[12].reference })).toBeVisible();
  await page.getByLabel("Dil", { exact: true }).selectOption("ru");
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.getByRole("heading", { name: "Заказы" })).toBeVisible();
  await expect(page.getByLabel("Статус", { exact: true })).toHaveValue("IN_TRANSIT");
  await expect(page.getByLabel("Поиск по коду или получателю")).toHaveValue(orders[12].reference);
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.getByLabel("Язык", { exact: true })).toHaveValue("ru");
  expect(await page.evaluate(() => localStorage.getItem("ct.language"))).toBe("ru");
});

test("default CSV exports all filtered pages without private fields", async ({ page }) => {
  await page.goto("/#/orders");
  await expect(page.getByRole("button", { name: orders[12].reference })).toBeVisible();
  await page.getByLabel("Status", { exact: true }).selectOption("IN_TRANSIT");
  await expect(page.locator("tbody tr")).toHaveCount(10);
  await page.getByRole("button", { name: "Export CSV" }).click();
  const dialog = page.getByRole("dialog", { name: "Export orders" });
  await expect(dialog.getByRole("checkbox")).not.toBeChecked();
  await expect(dialog).toContainText("12 matching orders");
  const downloadPromise = page.waitForEvent("download");
  await dialog.getByRole("button", { name: "Download CSV" }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/^couriertrack-orders-\d{4}-\d{2}-\d{2}\.csv$/);
  const stream = await download.createReadStream();
  const chunks: Buffer[] = [];
  for await (const chunk of stream) chunks.push(Buffer.from(chunk));
  const bytes = Buffer.concat(chunks);
  expect([...bytes.subarray(0, 3)]).toEqual([0xef, 0xbb, 0xbf]);
  const csv = bytes.toString("utf8");
  const lines = csv.trim().split(/\r?\n/);
  expect(lines).toHaveLength(13);
  expect(lines[0]).toContain("Tracking reference");
  for (const order of orders.slice(1)) expect(csv).toContain(order.reference);
  expect(csv).not.toContain(orders[0].reference);
  expect(csv).not.toMatch(/Private Recipient|Private Pickup|Private Destination/);
  expect(lines[0]).not.toMatch(/Recipient|Pickup|Destination/);
});