import { useCallback, useEffect, useRef, useState } from "react"
import { Send, Square, Plus, Wrench, ChevronDown, ChevronRight } from "lucide-react"
import { useChat, type ChatMessage, type ToolCallInfo } from "../hooks/useChat"
import { useI18n } from "../i18n"
import { cn } from "../lib/utils"

function MessageBubble({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === "user"
  const isTool = msg.role === "tool"

  if (isTool) {
    return (
      <div className="rounded-lg border border-white/5 bg-slate-800/50 p-2 text-xs text-slate-400">
        <span className="font-mono text-cyan-400">[{msg.name}]</span> {msg.content}
      </div>
    )
  }

  return (
    <div className={cn("rounded-xl p-3", isUser ? "bg-white/5 ml-12" : "bg-cyan-500/10 mr-12")}>
      {msg.isLoading && !msg.content ? (
        <div className="flex gap-1 py-1">
          <span className="h-2 w-2 animate-pulse rounded-full bg-cyan-400" />
          <span className="h-2 w-2 animate-pulse rounded-full bg-cyan-400 delay-75" />
          <span className="h-2 w-2 animate-pulse rounded-full bg-cyan-400 delay-150" />
        </div>
      ) : (
        <div className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</div>
      )}
      {msg.toolCalls && msg.toolCalls.length > 0 && <ToolCallsList calls={msg.toolCalls} />}
    </div>
  )
}

function ToolCallsList({ calls }: { calls: ToolCallInfo[] }) {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})

  return (
    <div className="mt-2 space-y-1">
      {calls.map((tc) => (
        <div key={tc.id} className="rounded-lg border border-white/5 bg-slate-900/50 p-2">
          <button
            onClick={() => setExpanded((p) => ({ ...p, [tc.id]: !p[tc.id] }))}
            className="flex w-full items-center gap-1 text-xs text-slate-300"
          >
            <Wrench size={12} className="text-cyan-400" />
            <span className="font-mono">{tc.name}</span>
            {tc.status === "done" ? (
              <span className="ml-auto text-emerald-400">done</span>
            ) : (
              <span className="ml-auto animate-pulse text-amber-400">running</span>
            )}
            {expanded[tc.id] ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
          </button>
          {expanded[tc.id] && (
            <div className="mt-1 space-y-1 text-xs">
              <div className="text-slate-400">
                参数: <code className="text-cyan-300">{JSON.stringify(tc.arguments, null, 2)}</code>
              </div>
              {tc.result && (
                <div className="text-slate-400">
                  结果: <span className="text-slate-200">{tc.result.slice(0, 200)}</span>
                </div>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}

export default function ChatPage() {
  const { t } = useI18n()
  const { messages, isStreaming, sendMessage, stopStreaming, clearChat } = useChat()
  const [input, setInput] = useState("")
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const handleSend = useCallback(() => {
    if (!input.trim()) return
    sendMessage(input.trim())
    setInput("")
  }, [input, sendMessage])

  const handleKey = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault()
        handleSend()
      }
    },
    [handleSend],
  )

  return (
    <section className="grid gap-4 lg:grid-cols-[1fr_280px]">
      {/* 对话区 */}
      <div className="flex flex-col rounded-2xl border border-white/10 bg-white/5">
        {/* 消息列表 */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3 max-h-[calc(100vh-280px)] min-h-[400px]">
          {messages.length === 0 && (
            <div className="flex h-full items-center justify-center text-slate-500">
              Hermes Demo — {t.chat.placeholder}
            </div>
          )}
          {messages.map((m) => (
            <MessageBubble key={m.id} msg={m} />
          ))}
          <div ref={bottomRef} />
        </div>

        {/* 输入区 */}
        <div className="border-t border-white/5 p-3 flex gap-2">
          <button
            onClick={clearChat}
            title={t.chat.newChat}
            className="rounded-xl bg-white/5 px-3 py-2 text-slate-400 hover:bg-white/10 transition"
          >
            <Plus size={18} />
          </button>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKey}
            className="flex-1 rounded-xl border border-white/10 bg-slate-950 px-3 py-2 outline-none text-sm"
            placeholder={t.chat.placeholder}
            disabled={isStreaming}
          />
          {isStreaming ? (
            <button
              onClick={stopStreaming}
              className="rounded-xl bg-red-500/80 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 transition"
            >
              <Square size={16} />
            </button>
          ) : (
            <button
              onClick={handleSend}
              disabled={!input.trim()}
              className="rounded-xl bg-cyan-500 px-4 py-2 text-sm font-medium text-slate-950 hover:bg-cyan-400 transition disabled:opacity-40"
            >
              <Send size={16} />
            </button>
          )}
        </div>
      </div>

      {/* 工具状态侧栏 */}
      <aside className="rounded-2xl border border-white/10 bg-white/5 p-4">
        <div className="mb-4 text-base font-semibold">{t.chat.toolStatus}</div>
        <div className="space-y-3 text-sm text-slate-300">
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-cyan-400" />
            {t.chat.sessionTree}
          </div>
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-emerald-400" />
            {t.chat.toolRecall}
          </div>
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-amber-400" />
            {t.chat.mcpAccess}
          </div>
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-violet-400" />
            {t.chat.memoryConsolidation}
          </div>
        </div>
      </aside>
    </section>
  )
}