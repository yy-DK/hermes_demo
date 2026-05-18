import { useCallback, useEffect, useState } from "react"
import { Settings, Key, Cpu, Brain, Wrench } from "lucide-react"
import { configApi, type ConfigInfo, type ModelsInfo } from "../lib/api"
import { useI18n } from "../i18n"

export default function ConfigPage() {
  const { t } = useI18n()
  const [config, setConfig] = useState<ConfigInfo | null>(null)
  const [models, setModels] = useState<ModelsInfo | null>(null)

  useEffect(() => {
    configApi.get().then(setConfig).catch(() => {})
    configApi.models().then(setModels).catch(() => {})
  }, [])

  if (!config) {
    return <div className="py-12 text-center text-slate-500">加载配置中…</div>
  }

  return (
    <section className="space-y-6 max-w-3xl">
      {/* 模型配置 */}
      <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
        <div className="flex items-center gap-2 mb-4">
          <Cpu size={18} className="text-cyan-400" />
          <h2 className="text-base font-semibold">{t.config.model}</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <ConfigItem label={t.config.provider} value={config.model.provider} />
          <ConfigItem label={t.config.model} value={config.model.name} />
          <ConfigItem label={t.config.apiKey} value={config.model.api_key_set ? "已配置" : "未配置"} highlight={config.model.api_key_set} />
          <ConfigItem label={t.config.apiBase} value={config.model.api_base || "默认"} />
          <ConfigItem label={t.config.temperature} value={String(config.model.temperature)} />
          <ConfigItem label={t.config.maxTokens} value={String(config.model.max_tokens)} />
          <ConfigItem label={t.config.contextWindow} value={String(config.model.context_window_tokens)} />
        </div>
      </div>

      {/* 记忆配置 */}
      <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
        <div className="flex items-center gap-2 mb-4">
          <Brain size={18} className="text-violet-400" />
          <h2 className="text-base font-semibold">记忆</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <ConfigItem label={t.config.memoryEnabled} value={config.memory.enabled ? "启用" : "禁用"} highlight={config.memory.enabled} />
          <ConfigItem label="整合阈值" value={String(config.memory.consolidate_threshold)} />
        </div>
      </div>

      {/* 工具召回配置 */}
      <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
        <div className="flex items-center gap-2 mb-4">
          <Wrench size={18} className="text-amber-400" />
          <h2 className="text-base font-semibold">工具召回</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <ConfigItem label={t.config.toolRagEnabled} value={config.tool_rag.enabled ? "启用" : "禁用"} highlight={config.tool_rag.enabled} />
          <ConfigItem label={t.config.topK} value={String(config.tool_rag.top_k)} />
          <ConfigItem label="工具阈值" value={String(config.tool_rag.tool_threshold)} />
        </div>
      </div>

      {/* 支持的模型 */}
      {models && (
        <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
          <div className="flex items-center gap-2 mb-4">
            <Key size={18} className="text-emerald-400" />
            <h2 className="text-base font-semibold">{t.config.supportedModels}</h2>
          </div>
          <div className="space-y-4">
            {models.providers.map((p) => (
              <div key={p.name} className="rounded-xl bg-white/5 p-3">
                <div className="flex items-center gap-2 mb-2">
                  <span className="font-medium text-sm">{p.name}</span>
                  <code className="text-xs text-slate-400 bg-slate-800 px-2 py-0.5 rounded">{p.prefix}</code>
                  <span className="ml-auto text-xs text-slate-500">环境变量: {p.env_key}</span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {p.models.map((m) => (
                    <span key={m} className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-xs text-cyan-300">{m}</span>
                  ))}
                </div>
                {p.note && <div className="mt-1 text-xs text-amber-400">{p.note}</div>}
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}

function ConfigItem({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <div className="rounded-xl bg-white/5 p-3">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className={`text-sm font-mono ${highlight ? "text-emerald-400" : "text-slate-200"}`}>{value}</div>
    </div>
  )
}