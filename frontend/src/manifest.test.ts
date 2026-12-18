import { describe, expect, it } from "vitest";
import { clearFilters, projectOrders, type Order } from "./api";
import { csvCell, manifest, maxOrders } from "./manifest";

function order(id: number, overrides: Partial<Order> = {}): Order {
  return {
    id: String(id), reference: `CT-${id}`, recipient_name: `Recipient ${id}`,
    pickup_address: "Private pickup", dropoff_address: "Private destination",
    courier_id: "courier-1", status: "CREATED", delivery_attempts: 0, version: 1,
    created_at: "2026-01-01T20:00:00Z", updated_at: "2026-01-02T00:00:00Z",
    ...overrides,
  };
}

describe("order CSV", () => {
  it("exports every filtered and sorted row, not just the visible page", () => {
    const rows = Array.from({ length: 27 }, (_, i) => order(i, {
      recipient_name: `Match ${String(26 - i).padStart(2, "0")}`,
    }));
    rows.push(order(30, { status: "DELIVERED", recipient_name: "Match 30" }));
    rows.push(order(31, { courier_id: "other", recipient_name: "Match 31" }));
    rows.push(order(32, { recipient_name: "Other" }));
    rows.push(order(33, { recipient_name: "Match 33", created_at: "2026-01-01T19:59:59Z" }));
    const filters = { ...clearFilters, q: "match", status: "CREATED", courier_id: "courier-1", start: "2026-01-02", end: "2026-01-02", sort: "recipient" };
    const page = projectOrders(rows, filters, 2, 10);
    expect(page.items).toHaveLength(10);
    expect(page.total).toBe(27);
    expect(page.allItems).toHaveLength(page.total);
    expect(page.status_counts).toEqual({ CREATED: 27, DELIVERED: 1 });
    const csv = manifest(page);
    const lines = csv.slice(1).trimEnd().split("\r\n");
    expect(lines).toHaveLength(page.total + 1);
    expect(lines.slice(1).map((line) => line.match(/^"([^"]+)"/)?.[1]))
      .toEqual(page.allItems.map((row) => row.reference));
    expect(page.allItems[0].reference).toBe("CT-26");
    expect(csv).not.toContain('"CT-30"');
  });

  it("uses a UTF-8 BOM, CSV quoting and CRLF, including commas, quotes and newlines", () => {
    const data = projectOrders([order(1, { reference: 'CT,"x"\r\nline' })], clearFilters, 1);
    const csv = manifest(data);
    expect(csv.startsWith('\uFEFF"Tracking reference"')).toBe(true);
    expect(csv).toContain('"CT,""x""\r\nline"');
    expect(csv.endsWith("\r\n")).toBe(true);
    expect(csvCell('a,"b"\nline')).toBe('"a,""b""\nline"');
  });

  it.each(["=1+1", "+SUM(A1)", "-1", "@SUM(A1)", "  =1", "\ttext", " \ttext", "\rtext", "\ntext", "\u00a0+1", "\u200b＝1", "\u2060@x", "\ufeff－1", "＋1", "＠name", "﹦1"])(
    "neutralizes spreadsheet injection in %j", (value) => {
      expect(csvCell(value)).toBe(`"'${value}"`);
    },
  );

  it("only exports names and addresses after explicit opt-in", () => {
    const data = projectOrders([order(1, { recipient_name: "=PRIVATE", pickup_address: "Private pickup", dropoff_address: "Private destination" })], clearFilters, 1);
    const regular = manifest(data);
    expect(regular).not.toContain("PRIVATE");
    expect(regular).not.toContain("Private pickup");
    expect(regular).not.toContain("Private destination");
    const privateCsv = manifest(data, true);
    expect(privateCsv).toContain('"\'=PRIVATE"');
    expect(privateCsv).toContain('"Private pickup"');
    expect(privateCsv).toContain('"Private destination"');
  });

  it("enforces the cap and validates projection counts and uniqueness", () => {
    const rows = Array.from({ length: maxOrders }, (_, i) => order(i));
    expect(() => manifest({ allItems: rows, total: maxOrders })).not.toThrow();
    expect(() => manifest({ allItems: [], total: 0 })).toThrow("between 1 and 2,000");
    expect(() => manifest({ allItems: [...rows, order(maxOrders)], total: maxOrders + 1 })).toThrow("between 1 and 2,000");
    expect(() => manifest({ allItems: rows.slice(0, 10), total: 11 })).toThrow("count is inconsistent");
    expect(() => manifest({ allItems: [rows[0], rows[0]], total: 2 })).toThrow("count is inconsistent");
  });
});
