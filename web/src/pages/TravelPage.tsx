import { useCallback, useEffect, useState } from "react"
import { MapPin, Plus, Check, X, Sparkles, Trash2 } from "lucide-react"
import { travelApi, type TravelPlan } from "../lib/api"
import { useI18n } from "../i18n"
import { formatTime } from "../lib/utils"

export default function TravelPage() {
  const { t } = useI18n()
  const [plans, setPlans] = useState<TravelPlan[]>([])
  const [selected, setSelected] = useState<TravelPlan | null>(null)
  const [showCreate, setShowCreate] = useState(false)
  const [generating, setGenerating] = useState(false)

  const loadPlans = useCallback(async () => {
    try { setPlans(await travelApi.listPlans()) } catch {}
  }, [])

  useEffect(() => { loadPlans() }, [loadPlans])

  const handleCreate = useCallback(async (data: { destination: string; start_date: string; end_date: string; preferences: string; budget: string }) => {
    try {
      const plan = await travelApi.createPlan(data)
      setShowCreate(false)
      await loadPlans()
      setSelected(plan)
    } catch {}
  }, [loadPlans])

  const handleDelete = useCallback(async (id: string) => {
    try {
      await travelApi.deletePlan(id)
      setPlans((prev) => prev.filter((p) => p.plan_id !== id))
      if (selected?.plan_id === id) setSelected(null)
    } catch {}
  }, [selected])

  const handleCandidateAction = useCallback(async (planId: string, candidateId: string, action: "accept" | "reject") => {
    try {
      await travelApi.updateCandidate(planId, candidateId, action)
      setSelected(await travelApi.getPlan(planId))
    } catch {}
  }, [])

  const handleGenerate = useCallback(async (planId: string) => {
    setGenerating(true)
    try {
      await travelApi.generateItinerary(planId)
      setSelected(await travelApi.getPlan(planId))
    } catch {} finally { setGenerating(false) }
  }, [])

  return (
    <section className="grid gap-4 lg:grid-cols-[320px_1fr]">
      <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold">{t.travel.title}</h2>
          <button onClick={() => setShowCreate(true)} className="rounded-lg bg-cyan-500 px-3 py-1 text-xs font-medium text-slate-950 hover:bg-cyan-400 transition">
            <Plus size={14} className="inline mr-1" />{t.travel.create}
          </button>
        </div>
        {plans.length === 0 ? (
          <div className="py-8 text-center text-slate-500">{t.travel.noPlans}</div>
        ) : (
          <div className="space-y-2 max-h-[calc(100vh-280px)] overflow-y-auto">
            {plans.map((plan) => (
              <div key={plan.plan_id} onClick={() => setSelected(plan)}
                className={`rounded-xl p-3 cursor-pointer transition ${selected?.plan_id === plan.plan_id ? "bg-cyan-500/20 border border-cyan-500/30" : "bg-white/5 hover:bg-white/10"}`}>
                <div className="flex items-center gap-2">
                  <MapPin size={14} className="text-cyan-400" />
                  <span className="font-medium text-sm">{plan.destination}</span>
                  <span className={`ml-auto text-xs px-2 py-0.5 rounded-full ${plan.status === "generated" ? "bg-emerald-500/20 text-emerald-400" : "bg-amber-500/20 text-amber-400"}`}>{plan.status}</span>
                </div>
                <div className="mt-1 text-xs text-slate-400">{plan.start_date && `${plan.start_date} ~ ${plan.end_date}`}</div>
                <div className="mt-1 flex items-center justify-between">
                  <span className="text-xs text-slate-500">{formatTime(plan.created_at)}</span>
                  <button onClick={(e) => { e.stopPropagation(); handleDelete(plan.plan_id) }} className="text-slate-500 hover:text-red-400"><Trash2 size={12} /></button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
        {showCreate ? (
          <CreatePlanForm t={t} onSubmit={handleCreate} onCancel={() => setShowCreate(false)} />
        ) : selected ? (
          <PlanDetail plan={selected} t={t} generating={generating} onCandidateAction={handleCandidateAction} onGenerate={handleGenerate} />
        ) : (
          <div className="py-12 text-center text-slate-500">{t.travel.create}或选择一个计划</div>
        )}
      </div>
    </section>
  )
}

function CreatePlanForm({ t, onSubmit, onCancel }: {
  t: ReturnType<typeof useI18n>["t"]
  onSubmit: (data: { destination: string; start_date: string; end_date: string; preferences: string; budget: string }) => void
  onCancel: () => void
}) {
  const [form, setForm] = useState({ destination: "", start_date: "", end_date: "", preferences: "", budget: "" })

  return (
    <div className="space-y-4">
      <h2 className="text-base font-semibold">{t.travel.create}</h2>
      <input value={form.destination} onChange={(e) => setForm((p) => ({ ...p, destination: e.target.value }))} placeholder={t.travel.destination} className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm outline-none" />
      <div className="grid grid-cols-2 gap-3">
        <input value={form.start_date} onChange={(e) => setForm((p) => ({ ...p, start_date: e.target.value }))} type="date" className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm outline-none" />
        <input value={form.end_date} onChange={(e) => setForm((p) => ({ ...p, end_date: e.target.value }))} type="date" className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm outline-none" />
      </div>
      <textarea value={form.preferences} onChange={(e) => setForm((p) => ({ ...p, preferences: e.target.value }))} placeholder={t.travel.preferences} className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm outline-none resize-none" rows={2} />
      <input value={form.budget} onChange={(e) => setForm((p) => ({ ...p, budget: e.target.value }))} placeholder={t.travel.budget} className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm outline-none" />
      <div className="flex gap-2">
        <button onClick={() => onSubmit(form)} disabled={!form.destination} className="rounded-xl bg-cyan-500 px-4 py-2 text-sm font-medium text-slate-950 hover:bg-cyan-400 transition disabled:opacity-40">{t.travel.create}</button>
        <button onClick={onCancel} className="rounded-xl bg-white/5 px-4 py-2 text-sm text-slate-300 hover:bg-white/10 transition">取消</button>
      </div>
    </div>
  )
}

function PlanDetail({ plan, t, generating, onCandidateAction, onGenerate }: {
  plan: TravelPlan; t: ReturnType<typeof useI18n>["t"]; generating: boolean
  onCandidateAction: (planId: string, candidateId: string, action: "accept" | "reject") => void
  onGenerate: (planId: string) => void
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <MapPin size={18} className="text-cyan-400" />
        <h2 className="text-lg font-semibold">{plan.destination}</h2>
        <span className={`ml-2 text-xs px-2 py-0.5 rounded-full ${plan.status === "generated" ? "bg-emerald-500/20 text-emerald-400" : "bg-amber-500/20 text-amber-400"}`}>{plan.status}</span>
      </div>
      {plan.start_date && <div className="text-sm text-slate-400">{plan.start_date} ~ {plan.end_date}</div>}
      {plan.preferences && <div className="text-sm text-slate-300">偏好: {plan.preferences}</div>}
      {plan.budget && <div className="text-sm text-slate-300">预算: {plan.budget}</div>}

      {plan.candidates.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-300">{t.travel.candidates}</h3>
          <div className="space-y-2">
            {plan.candidates.map((c) => (
              <div key={c.id} className="flex items-center gap-2 rounded-xl bg-white/5 p-2">
                <MapPin size={14} className="text-slate-400" />
                <span className="flex-1 text-sm">{c.name}</span>
                <span className={`text-xs px-2 py-0.5 rounded-full ${c.status === "accepted" ? "bg-emerald-500/20 text-emerald-400" : c.status === "rejected" ? "bg-red-500/20 text-red-400" : "bg-slate-500/20 text-slate-400"}`}>{c.status}</span>
                {c.status === "pending" && (<>
                  <button onClick={() => onCandidateAction(plan.plan_id, c.id, "accept")} className="text-emerald-400 hover:text-emerald-300"><Check size={14} /></button>
                  <button onClick={() => onCandidateAction(plan.plan_id, c.id, "reject")} className="text-red-400 hover:text-red-300"><X size={14} /></button>
                </>)}
              </div>
            ))}
          </div>
        </div>
      )}

      <button onClick={() => onGenerate(plan.plan_id)} disabled={generating} className="rounded-xl bg-cyan-500 px-4 py-2 text-sm font-medium text-slate-950 hover:bg-cyan-400 transition disabled:opacity-40">
        <Sparkles size={14} className="inline mr-1" />{generating ? "生成中…" : t.travel.generate}
      </button>

      {plan.itinerary && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-300">{t.travel.itinerary}</h3>
          <div className="rounded-xl bg-white/5 p-4 text-sm whitespace-pre-wrap leading-relaxed">{plan.itinerary}</div>
        </div>
      )}
    </div>
  )
}