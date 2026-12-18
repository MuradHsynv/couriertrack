import { describe, it, expect } from "vitest";
import { languageOf, orderCount, translate, dateText } from "./locale";
import { messages } from "./messages";
describe("locale catalog", () => {
  it("has nonempty translations with matching placeholders", () => {
    const tokens = (s: string) => s.match(/\{\w+\}/g)?.sort() ?? [];
    for (const [id, entry] of Object.entries(messages)) {
      for (const locale of ["az", "ru"] as const) {
        expect(entry[locale].trim(), id).not.toBe("");
        expect(tokens(entry[locale]), id).toEqual(tokens(id));
      }
    }
  });
  it("falls back to English, formats counts and keeps Baku time", () => {
    expect(languageOf("unsupported")).toBe("en");
    expect(languageOf(null)).toBe("en");
    expect(orderCount(1, "en")).toBe("1 order");
    expect(orderCount(2, "az")).toBe("2 sifariş");
    expect([1, 2, 11, 21].map((n) => orderCount(n, "ru"))).toEqual([
      "1 заказ",
      "2 заказа",
      "11 заказов",
      "21 заказ",
    ]);
    expect(
      translate("ru", "Showing {first}–{last} of {total} orders", {
        first: 1,
        last: 5,
        total: 7,
      }),
    ).toBe("Заказы 1–5 из 7");
    expect(dateText("2026-12-18T05:15:00Z", "ru")).toContain("09:15");
  });
});
