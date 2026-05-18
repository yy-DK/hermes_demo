/** 通用工具函数。 */

import { type ClassValue, clsx } from "clsx";

/** 合并 className，简化条件样式拼接 */
export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}

/** 格式化 ISO 时间字符串 */
export function formatTime(iso?: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** 截断文本 */
export function truncate(text: string, max: number): string {
  return text.length > max ? text.slice(0, max) + "…" : text;
}