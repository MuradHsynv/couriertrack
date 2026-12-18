import { describe, it, expect } from "vitest";
import { clearFilters, type Order } from "./api";
import { collectOrders, csvCell, manifest } from "./manifest";

const item = {
  id: "1",
  reference: "CT-TEST",
  status: "CREATED",
  delivery_attempts: 0,
  recipient_name: "Əli",
  pickup_address: "A",
  dropoff_address: "B",
  created_at: "2026-01-01T04:00:00+04:00",
  updated_at: "2026-01-01T04:00:01+04:00",
} as Order;
const page = (items: Order[], total = items.length) => ({
  items,
  total,
  status_counts: {},
  max_attempts: 3,
  max_active_orders: 5,
});
describe("order manifests", () => {
  it("translates CSV columns and statuses while preserving recipient data", () => {
    const az = manifest([item], true, "az");
    expect(az).toContain("İzləmə kodu");
    expect(az).toContain("Təyin edilməyib");
    const ru = manifest([item], true, "ru");
    expect(ru).toContain("Код отслеживания");
    expect(ru).toContain("Əli");
    expect(ru).toContain("CT-TEST");
  });
  it("quotes lines and neutralizes spreadsheet formulas", () => {
    expect(csvCell('x,"y"\n')).toBe('"x,""y""\n"');
    for (const text of ["=2+2", " +10", "\t@abc", "-4", "＝4"])
      expect(csvCell(text).startsWith("\"'")).toBe(true);
  });
  it("omits addresses by default and converts timestamps to UTC", () => {
    expect(manifest([item], false)).not.toContain("Əli");
    expect(manifest([item], false)).toContain("2026-01-01T00:00:00.000Z");
    expect(manifest([item], true)).toContain("Əli");
  });
  it("uses the same search across pages and rejects duplicate rows", async () => {
    const first = Array.from({ length: 100 }, (_, i) => ({
      ...item,
      id: String(i),
    }));
    const filters = { ...clearFilters, q: "A+B" };
    const rows = await collectOrders(
      filters,
      101,
      new AbortController().signal,
      async (path) => {
        expect(path).toContain("q=A%2BB");
        return page(
          path.includes("offset=100") ? [{ ...item, id: "100" }] : first,
          101,
        );
      },
    );
    expect(rows).toHaveLength(101);
    await expect(
      collectOrders(filters, 2, new AbortController().signal, async () =>
        page([item, item]),
      ),
    ).rejects.toThrow("changed");
  });
  it("rejects excessive or changing totals and a cancelled export", async () => {
    const ac = new AbortController();
    await expect(collectOrders(clearFilters, 2001, ac.signal)).rejects.toThrow(
      "Narrow",
    );
    await expect(
      collectOrders(clearFilters, 2, ac.signal, async () => page([item])),
    ).rejects.toThrow("changed");
    ac.abort();
    await expect(collectOrders(clearFilters, 1, ac.signal)).rejects.toThrow();
  });
});
