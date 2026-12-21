import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  languageOf, languages, readLanguagePreference, translate, writeLanguagePreference,
  type Language, type TranslationValues,
} from "./locale";

type TranslationContext = {
  language: Language;
  setLanguage: (language: Language) => void;
  t: (key: string, values?: TranslationValues) => string;
};

// Rendering outside a provider is safe and uses English rather than crashing.
const Context = createContext<TranslationContext>({
  language: "en",
  setLanguage: () => {},
  t: (key, values) => translate("en", key, values),
});

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, updateLanguage] = useState<Language>(readLanguagePreference);
  const setLanguage = useCallback((value: Language) => updateLanguage(languageOf(value)), []);
  const t = useCallback((key: string, values?: TranslationValues) => translate(language, key, values), [language]);
  const context = useMemo(() => ({ language, setLanguage, t }), [language, setLanguage, t]);

  useEffect(() => {
    if (typeof document !== "undefined") document.documentElement.lang = language;
    writeLanguagePreference(language);
  }, [language]);

  return <Context.Provider value={context}>{children}</Context.Provider>;
}

export function useTranslation(): TranslationContext {
  return useContext(Context);
}

export function LanguagePicker() {
  const { language, setLanguage, t } = useTranslation();
  return (
    <select aria-label={t("Language")} value={language} onChange={(event) => setLanguage(languageOf(event.target.value))}>
      {Object.entries(languages).map(([code, name]) => <option key={code} value={code} lang={code}>{name}</option>)}
    </select>
  );
}