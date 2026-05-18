/** Toast 通知组件。 */

import { useToast, type ToastItem } from "../../hooks/useToast";
import { X } from "lucide-react";
import { cn } from "../../lib/utils";

export function ToastContainer() {
  // 此组件需配合全局 useToast 实例使用
  return null;
}

export function ToastList({ toasts, onRemove }: { toasts: ToastItem[]; onRemove: (id: string) => void }) {
  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={cn(
            "flex items-center gap-2 rounded-xl px-4 py-2 text-sm shadow-lg",
            t.type === "error" && "bg-red-500/90 text-white",
            t.type === "success" && "bg-emerald-500/90 text-white",
            t.type === "info" && "bg-slate-700/90 text-slate-100",
          )}
        >
          <span className="flex-1">{t.message}</span>
          <button onClick={() => onRemove(t.id)} className="opacity-60 hover:opacity-100">
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}