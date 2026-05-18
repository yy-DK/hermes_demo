import { useCallback, useEffect, useState } from "react"
import { GitBranch, Trash2 } from "lucide-react"
import { sessionsApi, type SessionSummary, type SessionDetail } from "../lib/api"
import { useI18n } from "../i18n"
import { formatTime, truncate } from "../lib/utils"

interface TreeNode extends SessionSummary {
  children: TreeNode[]
}

function buildTree(sessions: SessionSummary[]): TreeNode[] {
  const map = new Map<string, TreeNode>()
  sessions.forEach((s) => map.set(s.session_id, { ...s, children: [] }))
  const roots: TreeNode[] = []
  map.forEach((node) => {
    if (node.parent_session_id && map.has(node.parent_session_id)) {
      map.get(node.parent_session_id)!.children.push(node)
    } else {
      roots.push(node)
    }
  })
  return roots
}

export default function SessionsPage() {
  const { t } = useI18n()
  const [sessions, setSessions] = useState<SessionSummary[]>([])
  const [selected, setSelected] = useState<SessionDetail | null>(null)
  const [loading, setLoading] = useState(false)

  const loadList = useCallback(async () => {
    setLoading(true)
    try {
      const list = await sessionsApi.list()
      setSessions(list)
    } catch {
      // 加载失败
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { loadList() }, [loadList])

  const handleSelect = useCallback(async (id: string) => {
    try {
      const detail = await sessionsApi.get(id)
      setSelected(detail)
    } catch {
      // 加载失败
    }
  }, [])

  const handleDelete = useCallback(async (id: string) => {
    try {
      await sessionsApi.delete(id)
      setSessions((prev) => prev.filter((s) => s.session_id !== id))
      if (selected?.session_id === id) setSelected(null)
    } catch {
      // 删除失败
    }
  }, [selected])

  const handleBranch = useCallback(async (id: string) => {
    try {
      await sessionsApi.branch(id, id, 0)
      await loadList()
    } catch {
      // 分支失败
    }
  }, [loadList])

  const tree = buildTree(sessions)

  return (
    <section className="grid gap-4 lg:grid-cols-[1fr_1fr]">
      <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-base font-semibold">{t.sessions.title}</h2>
          <button onClick={loadList} className="rounded-lg bg-white/5 px-3 py-1 text-xs text-slate-300 hover:bg-white/10 transition">
            刷新
          </button>
        </div>
        {loading ? (
          <div className="py-8 text-center text-slate-500">加载中…</div>
        ) : sessions.length === 0 ? (
          <div className="py-8 text-center text-slate-500">{t.sessions.empty}</div>
        ) : (
          <div className="space-y-1 max-h-[calc(100vh-280px)] overflow-y-auto">
            {tree.map((node) => (
              <SessionNode key={node.session_id} node={node} depth={0} selectedId={selected?.session_id} onSelect={handleSelect} onDelete={handleDelete} onBranch={handleBranch} t={t} />
            ))}
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-white/10 bg-white/5 p-4">
        <h2 className="mb-4 text-base font-semibold">会话详情</h2>
        {selected ? (
          <div className="space-y-3 max-h-[calc(100vh-280px)] overflow-y-auto">
            <div className="text-xs text-slate-400">ID: {selected.session_id} · {formatTime(selected.created_at)}</div>
            {selected.messages.map((m, i) => (
              <div key={i} className={`rounded-lg p-2 text-sm ${m.role === "user" ? "bg-white/5" : "bg-cyan-500/10"}`}>
                <div className="mb-1 text-xs text-slate-400">{m.role}</div>
                <div className="whitespace-pre-wrap">{truncate(m.content, 300)}</div>
              </div>
            ))}
          </div>
        ) : (
          <div className="py-8 text-center text-slate-500">选择一个会话查看详情</div>
        )}
      </div>
    </section>
  )
}

function SessionNode({ node, depth, selectedId, onSelect, onDelete, onBranch, t }: {
  node: TreeNode; depth: number; selectedId?: string; onSelect: (id: string) => void; onDelete: (id: string) => void; onBranch: (id: string) => void; t: ReturnType<typeof useI18n>["t"]
}) {
  const [expanded, setExpanded] = useState(true)
  const isSelected = selectedId === node.session_id

  return (
    <div style={{ paddingLeft: depth * 16 }}>
      <div className={`flex items-center gap-2 rounded-lg px-2 py-1.5 text-sm cursor-pointer transition ${isSelected ? "bg-cyan-500/20 text-cyan-300" : "hover:bg-white/5 text-slate-300"}`}>
        {node.children.length > 0 && (
          <button onClick={() => setExpanded(!expanded)} className="text-slate-500">
            {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
        )}
        <span className="flex-1 truncate" onClick={() => onSelect(node.session_id)}>
          {node.title || node.session_id}
        </span>
        <button onClick={() => onBranch(node.session_id)} title={t.sessions.branch} className="text-slate-500 hover:text-cyan-400">
          <GitBranch size={14} />
        </button>
        <button onClick={() => onDelete(node.session_id)} title={t.sessions.delete} className="text-slate-500 hover:text-red-400">
          <Trash2 size={14} />
        </button>
      </div>
      {expanded && node.children.map((child) => (
        <SessionNode key={child.session_id} node={child} depth={depth + 1} selectedId={selectedId} onSelect={onSelect} onDelete={onDelete} onBranch={onBranch} t={t} />
      ))}
    </div>
  )
}