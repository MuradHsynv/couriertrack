import { afterEach, describe, expect, it, vi } from "vitest";
import { clearFilters, counts, loadOrders, projectOrders, steps, type Order } from "./api";
import { manifest } from "./manifest";

const order = (id: string, status: Order["status"], name: string, created_at: string): Order => ({
  id, status, recipient_name: name, created_at, updated_at: created_at,
  reference: `CT-${id}`, pickup_address: "Pickup", dropoff_address: "Dropoff",
  courier_id: null, delivery_attempts: 0, version: 0,
});

afterEach(() => vi.unstubAllGlobals());

describe("dispatcher preview", () => {
  it("filters literal search, status and Baku calendar dates before paging", () => {
    const orders = [
      order("1", "CREATED", "Alicia 100%", "2026-01-01T19:59:59Z"),
      order("2", "ASSIGNED", "Alicia 100%", "2026-01-01T20:00:00Z"),
      order("3", "DELIVERED", "Alicia 10000", "2026-01-02T08:00:00Z"),
    ];
    const filters = { ...clearFilters, q: "100%", start: "2026-01-02", end: "2026-01-02" };
    const page = projectOrders(orders, filters, 1, 1);
    expect(page.items.map((row) => row.id)).toEqual(["2"]);
    expect(page.total).toBe(1);
    expect(counts(page)).toEqual([1, 0, 0, 0]);
    expect(projectOrders(orders, { ...clearFilters, status: "ASSIGNED" }, 1).status_counts)
      .toEqual({ CREATED: 1, ASSIGNED: 1, DELIVERED: 1 });
  });

  it("uses backend pages and includes the dispatcher actor", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => Array.from({ length: 100 }, (_, i) => order(String(i), "CREATED", "A", "2026-01-01T00:00:00Z")) })
      .mockResolvedValueOnce({ ok: true, json: async () => [] });
    vi.stubGlobal("fetch", fetchMock);
    expect(await loadOrders()).toHaveLength(100);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/orders?limit=100&offset=0");
    expect(fetchMock.mock.calls[0][1].headers["X-Actor"]).toBe("dispatcher-ui");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/orders?limit=100&offset=100");
  });

  it("rejects detectable duplicates from a changing paginated list", async () => {
    const first = Array.from({ length: 100 }, (_, i) => order(String(i), "CREATED", "A", "2026-01-01T00:00:00Z"));
    vi.stubGlobal("fetch", vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => first })
      .mockResolvedValueOnce({ ok: true, json: async () => [first[0]] }));
    await expect(loadOrders()).rejects.toThrow("changed while loading");
  });

  it("rejects the 10,000-order boundary rather than exposing a possibly truncated list", async () => {
    let offset = 0;
    vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => {
      const start = offset;
      offset += 100;
      return { ok: true, json: async () => Array.from({ length: 100 }, (_, i) => order(String(start + i), "CREATED", "A", "2026-01-01T00:00:00Z")) };
    }));
    await expect(loadOrders()).rejects.toThrow("fewer than 10,000 orders");
    expect(offset).toBe(10000);
  });

  it("propagates errors encountered while loading later pages", async () => {
    const first = Array.from({ length: 100 }, (_, i) => order(String(i), "CREATED", "A", "2026-01-01T00:00:00Z"));
    vi.stubGlobal("fetch", vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => first })
      .mockRejectedValueOnce(new Error("network failed")));
    await expect(loadOrders()).rejects.toThrow("network failed");
  });

  it("exports matching records from every fetched API page", async () => {
    const orders = Array.from({ length: 235 }, (_, i) => order(String(i), i % 2 ? "CREATED" : "DELIVERED", "A", "2026-01-01T00:00:00Z"));
    let offset = 0;
    vi.stubGlobal("fetch", vi.fn().mockImplementation(async () => {
      const batch = orders.slice(offset, offset + 100);
      offset += 100;
      return { ok: true, json: async () => batch };
    }));
    const projection = projectOrders(await loadOrders(), { ...clearFilters, status: "CREATED" }, 2);
    const csv = manifest(projection);
    expect(projection.items).toHaveLength(10);
    expect(projection.total).toBe(117);
    expect(csv.slice(1).trimEnd().split("\r\n")).toHaveLength(118);
    expect(csv).toContain('"CT-1"');
    expect(csv).toContain('"CT-233"');
    expect(csv).not.toContain('"CT-234"');
  });

  it("leaves retry limit enforcement to the backend", () => {
    expect(steps("FAILED")).toEqual(["IN_TRANSIT", "CANCELLED"]);
    expect(steps("DELIVERED")).toEqual([]);
  });
});
