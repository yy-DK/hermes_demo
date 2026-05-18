/** 语言切换组件。 */

import { Globe } from "lucide-react";
import { useI18n } from "../i18n";

export function LanguageSwitcher() {
  const { locale, setLocale } = useI18n();
  return (
    <button
      onClick={() => setLocale(locale === "zh" ? "en" : "zh")}
      className="flex items-center gap-1 rounded-full px-2 py-1 text-xs bg-white/5 text-slate-300 hover:bg-white/10 transition"
    >
      <Globe size={14} />
      {locale === "zh" ? "EN" : "中"}
    </button>
  );
}