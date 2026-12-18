import { describe, it, expect } from "vitest";
import { clearFilters, counts, orderQuery, steps } from "./api";
describe("dispatcher contracts", () => {
  it("escapes search terms and pages on the server", () => {
    const url = new URL(
      orderQuery({ ...clearFilters, q: "A&B #3" }, 3),
      "https://example.test",
    );
    expect(url.searchParams.get("q")).toBe("A&B #3");
    expect(url.searchParams.get("offset")).toBe("20");
    expect(url.searchParams.has("status")).toBe(false);
  });
  it("keeps cancellation available after the configured retry limit", () => {
    expect(steps("FAILED", 3, 3)).toEqual(["CANCELLED"]);
    expect(steps("FAILED", 2, 3)).toContain("IN_TRANSIT");
    expect(steps("DELIVERED", 0, 3)).toEqual([]);
    expect(steps("CANCELLED", 0, 3)).toEqual([]);
  });
  it("counts statuses across pages and represents empty categories", () => {
    expect(
      counts({
        items: [],
        total: 2,
        max_attempts: 3,
        max_active_orders: 5,
        status_counts: { CREATED: 17, ASSIGNED: 5, DELIVERED: 2 },
      }),
    ).toEqual([24, 17, 0, 2]);
  });
});
