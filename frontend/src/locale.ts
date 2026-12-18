import { errorMessages, messages, type Message } from "./messages";

export const languages = { en: "English", az: "Azərbaycanca", ru: "Русский" } as const;
export type Language = keyof typeof languages;
export type TranslationValues = Record<string, string | number>;
export const LANGUAGE_STORAGE_KEY = "ct.language";

/** Unsupported, missing or corrupt preferences always resolve to English. */
export function languageOf(value: unknown): Language {
  return value === "az" || value === "ru" ? value : "en";
}

type StorageAccess = () => Pick<Storage, "getItem" | "setItem">;
const browserStorage: StorageAccess = () => window.localStorage;

export function readLanguagePreference(storage: StorageAccess = browserStorage): Language {
  try {
    return languageOf(storage().getItem(LANGUAGE_STORAGE_KEY));
  } catch {
    return "en";
  }
}

export function writeLanguagePreference(language: Language, storage: StorageAccess = browserStorage): void {
  try {
    storage().setItem(LANGUAGE_STORAGE_KEY, languageOf(language));
  } catch {
    // Keep the in-memory selection when storage is blocked or unavailable.
  }
}

/** Unknown keys remain English; absent placeholders remain visible for diagnosis. */
export function translate(language: Language, key: string, values?: TranslationValues): string {
  const selected = languageOf(language);
  const known = Object.prototype.hasOwnProperty.call(messages, key);
  const text = selected === "en" || !known ? key : messages[key as Message][selected];
  return text.replace(/\{(\w+)\}/g, (placeholder, name: string) =>
    values && Object.prototype.hasOwnProperty.call(values, name)
      ? String(values[name])
      : placeholder,
  );
}

/** Map stable API codes to safe text; never expose arbitrary server messages. */
export function translateError(language: Language, code: string): string {
  const key = Object.prototype.hasOwnProperty.call(errorMessages, code)
    ? errorMessages[code as keyof typeof errorMessages]
    : "Service unavailable. Please try again.";
  return translate(language, key);
}

/** Format an API timestamp in Baku time, independently of the browser timezone. */
export function dateText(time: string, language: Language): string {
  const date = new Date(time);
  if (Number.isNaN(date.getTime())) return time;
  const selected = languageOf(language);
  return new Intl.DateTimeFormat(selected === "en" ? "en-GB" : selected, {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Asia/Baku",
  }).format(date);
}