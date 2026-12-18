import { messages, type Message } from "./messages";
export const languages = {
  az: "Azərbaycanca",
  en: "English",
  ru: "Русский",
} as const;
export type Language = keyof typeof languages;
export function languageOf(value: string | null): Language {
  return value === "ru" || value === "az" ? value : "en";
}
export function translate(
  language: Language,
  key: Message,
  values?: Record<string, number | string>,
): string {
  const text = language === "en" ? key : messages[key][language];
  return values
    ? text.replace(/\{(\w+)\}/g, (match, k) => String(values[k] ?? match))
    : text;
}
export function orderCount(n: number, language: Language) {
  const plural = new Intl.PluralRules(language).select(n);
  const word =
    language === "az"
      ? "sifariş"
      : language === "en"
        ? plural === "one"
          ? "order"
          : "orders"
        : plural === "one"
          ? "заказ"
          : plural === "few"
            ? "заказа"
            : "заказов";
  return n.toLocaleString(language) + " " + word;
}
export function dateText(time: string, language: Language) {
  return new Intl.DateTimeFormat(language === "en" ? "en-GB" : language, {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Asia/Baku",
  }).format(new Date(time));
}
