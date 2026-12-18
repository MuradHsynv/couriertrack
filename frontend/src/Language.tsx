import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import { languageOf, languages, translate, type Language } from "./locale";
import type { Message } from "./messages";
const preference = "ct.language";
const Context = createContext<{
  language: Language;
  setLanguage: (language: Language) => void;
} | null>(null);
function initialLanguage() {
  try {
    return languageOf(localStorage.getItem(preference));
  } catch {
    return "en" as const;
  }
}
export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>(initialLanguage);
  useEffect(() => {
    document.documentElement.lang = language;
    try {
      localStorage.setItem(preference, language);
    } catch {
      /* The selection still applies to this tab. */
    }
  }, [language]);
  return (
    <Context.Provider value={{ language, setLanguage }}>
      {children}
    </Context.Provider>
  );
}
export function useTranslation() {
  const context = useContext(Context);
  if (!context) throw Error("Missing LanguageProvider");
  const { language } = context;
  const t = useCallback(
    (key: Message, values?: Record<string, string | number>) =>
      translate(language, key, values),
    [language],
  );
  return { ...context, t };
}
export function LanguagePicker() {
  const { t, language, setLanguage } = useTranslation();
  return (
    <div className="languagePicker">
      <span aria-hidden="true">{language.toUpperCase()}</span>
      <select
        value={language}
        aria-label={t("Language")}
        onChange={(e) => setLanguage(languageOf(e.target.value))}
      >
        {Object.entries(languages).map(([code, name]) => (
          <option key={code} value={code} lang={code}>
            {name}
          </option>
        ))}
      </select>
    </div>
  );
}
