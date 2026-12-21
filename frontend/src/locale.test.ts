import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { LanguageProvider, useTranslation } from "./Language";
import { ApiError, clearFilters, projectOrders, type Order } from "./api";
import { localizeManifestHeader } from "./ExportManifest";
import { manifest } from "./manifest";
import { Badge, Failure, Pager, Title } from "./ui";
import { errorMessages, messages } from "./messages";
import {
  dateText, languageOf, LANGUAGE_STORAGE_KEY, readLanguagePreference,
  translate, translateError, writeLanguagePreference,
} from "./locale";

afterEach(() => vi.unstubAllGlobals());

describe("localization foundation", () => {
  it("has nonempty translations with matching placeholders for every catalog entry", () => {
    const tokens = (text: string) => text.match(/\{\w+\}/g)?.sort() ?? [];
    for (const [key, translations] of Object.entries(messages)) {
      for (const language of ["az", "ru"] as const) {
        expect(translations[language].trim(), `${language}: ${key}`).not.toBe("");
        expect(tokens(translations[language]), `${language}: ${key}`).toEqual(tokens(key));
      }
    }
  });

  it("translates literal keys, interpolates repeated values and preserves unknown placeholders", () => {
    expect(translate("ru", "Showing {first}–{last} of {total} orders", { first: 1, last: 5, total: 7 }))
      .toBe("Заказы 1–5 из 7");
    expect(translate("az", "Remove {reference} from saved parcels", { reference: "CT-ABC123" }))
      .toBe("CT-ABC123 kodunu saxlanmış bağlamalardan sil");
    expect(translate("ru", "Unknown {x}, {x}, {missing}", { x: 0 }))
      .toBe("Unknown 0, 0, {missing}");
    expect(translate("ru", "toString")).toBe("toString");
    expect(translate("en", "{toString}", {})).toBe("{toString}");
  });

  it("defaults invalid languages and preferences to English and tolerates blocked storage", () => {
    expect([languageOf(null), languageOf("AZ"), languageOf("fr"), languageOf("az"), languageOf("ru")])
      .toEqual(["en", "en", "en", "az", "ru"]);
    let value: string | null = "ru";
    const storage = () => ({
      getItem: (key: string) => key === LANGUAGE_STORAGE_KEY ? value : null,
      setItem: (key: string, next: string) => { if (key === LANGUAGE_STORAGE_KEY) value = next; },
    });
    expect(readLanguagePreference(storage)).toBe("ru");
    writeLanguagePreference("az", storage);
    expect(readLanguagePreference(storage)).toBe("az");
    value = "invalid";
    expect(readLanguagePreference(storage)).toBe("en");
    const blocked = () => { throw new Error("storage denied"); };
    expect(readLanguagePreference(blocked)).toBe("en");
    expect(() => writeLanguagePreference("ru", blocked)).not.toThrow();
    expect(translate("unsupported" as "en", "Orders")).toBe("Orders");
  });

  it("maps known API errors and uses a safe fallback for unknown codes", () => {
    for (const key of Object.values(errorMessages)) expect(key in messages).toBe(true);
    expect(translateError("az", "VERSION_CONFLICT")).toBe(messages[errorMessages.VERSION_CONFLICT].az);
    expect(translateError("ru", "unexpected private server text")).toBe(messages[errorMessages.UNKNOWN].ru);
    expect(translateError("en", "toString")).toBe(errorMessages.UNKNOWN);
  });

  it("renders safely without a provider and initializes a provider from browser preferences", () => {
    function Consumer() {
      const { language, t } = useTranslation();
      return createElement("span", null, `${language}: ${t("Orders")}`);
    }
    expect(renderToStaticMarkup(createElement(Consumer))).toBe("<span>en: Orders</span>");
    vi.stubGlobal("window", { localStorage: { getItem: () => "az" } });
    expect(renderToStaticMarkup(createElement(LanguageProvider, null, createElement(Consumer))))
      .toBe("<span>az: Sifarişlər</span>");
  });

  it("formats all languages in Baku time across a UTC day boundary", () => {
    const timestamp = "2026-12-17T22:15:00Z";
    for (const language of ["en", "az", "ru"] as const) {
      const expected = new Intl.DateTimeFormat(language === "en" ? "en-GB" : language, {
        dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Baku",
      }).format(new Date(timestamp));
      expect(dateText(timestamp, language)).toBe(expected);
      expect(dateText(timestamp, language)).toContain("02:15");
      expect(dateText(timestamp, language)).toContain("18");
    }
    expect(dateText("invalid", "en")).toBe("invalid");
  });

  it("renders shared controls and safe error messages in the selected language", () => {
    vi.stubGlobal("window", { localStorage: { getItem: () => "ru" } });
    const render = (element: ReturnType<typeof createElement>) => renderToStaticMarkup(createElement(LanguageProvider, null, element));
    expect(render(createElement(Badge, { status: "IN_TRANSIT" }))).toContain("В пути");
    expect(render(createElement(Title, { name: "Orders", description: "Manage assignments and delivery progress." }))).toContain("Заказы");
    expect(render(createElement(Pager, { page: 1, total: 3, size: 10, setPage: () => {} }))).toContain("Заказы 1–3 из 3");
    const validation = render(createElement(Failure, { error: new ApiError("private input", "VALIDATION_ERROR", 422) }));
    expect(validation).toContain(messages[errorMessages.VALIDATION_ERROR].ru);
    expect(validation).not.toContain("private input");
    const unknown = render(createElement(Failure, { error: new Error("secret"), retry: () => {} }));
    expect(unknown).toContain(messages[errorMessages.UNKNOWN].ru);
    expect(unknown).toContain(messages.Retry.ru);
    expect(unknown).not.toContain("secret");
    expect(render(createElement(Failure, { error: new Error("The order list changed while loading. Please retry.") })))
      .toContain(messages["The order list changed while loading. Please retry."].ru);
  });

  it("localizes CSV headers without changing private values, status, timestamps or escaping", () => {
    const order: Order = { id: "1", reference: "CT-ABC123", recipient_name: "=private", pickup_address: "Baku", dropoff_address: "Moscow", courier_id: null, status: "CREATED", delivery_attempts: 0, version: 1, created_at: "2026-01-01T00:00:00Z", updated_at: "2026-01-01T00:00:00Z" };
    const original = manifest(projectOrders([order], clearFilters, 1), true);
    const english = localizeManifestHeader(original, true, (key) => translate("en", key));
    const russian = localizeManifestHeader(original, true, (key) => translate("ru", key));
    expect(english).toBe(original);
    expect(russian).toContain('"Код отслеживания","Статус"');
    expect(russian.slice(russian.indexOf("\r\n"))).toBe(original.slice(original.indexOf("\r\n")));
    expect(russian).toContain('"\'=private"');
  });
});