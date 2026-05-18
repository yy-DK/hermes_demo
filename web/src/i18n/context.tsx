/** 国际化上下文，提供语言切换与翻译函数。 */

import { createContext, useContext, useState, type ReactNode } from "react";
import type { I18nDict, Locale } from "./types";
import zh from "./zh";
import en from "./en";

const dicts: Record<Locale, I18nDict> = { zh, en };

interface I18nContextValue {
  locale: Locale;
  t: I18nDict;
  setLocale: (l: Locale) => void;
}

const I18nContext = createContext<I18nContextValue>({
  locale: "zh",
  t: zh,
  setLocale: () => {},
});

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>("zh");
  return (
    <I18nContext.Provider value={{ locale, t: dicts[locale], setLocale }}>
      {children}
    </I18nContext.Provider>
  );
}

export function useI18n() {
  return useContext(I18nContext);
}