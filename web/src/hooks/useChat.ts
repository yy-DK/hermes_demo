/** 对话 hook，管理消息流、SSE 连接和会话状态。 */

import { useCallback, useRef, useState } from "react";
import { chatStream, sessionsApi, type Message, type SessionSummary } from "../lib/api";

export interface ChatMessage extends Message {
  id: string;
  toolCalls?: ToolCallInfo[];
  isLoading?: boolean;
}

export interface ToolCallInfo {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  result?: string;
  status: "pending" | "done" | "error";
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(
    (text: string) => {
      if (!text.trim() || isStreaming) return;

      const userMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: "user",
        content: text,
      };
      const assistantMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: "",
        isLoading: true,
      };

      setMessages((prev) => [...prev, userMsg, assistantMsg]);
      setIsStreaming(true);

      const toolCallsMap = new Map<string, ToolCallInfo>();

      const ctrl = chatStream(
        text,
        sessionId,
        null,
        (event) => {
          const type = event.type as string;

          if (type === "text") {
            const content = (event.content as string) || "";
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsg.id ? { ...m, content: m.content + content } : m,
              ),
            );
          } else if (type === "tool_call") {
            const tc: ToolCallInfo = {
              id: (event.id as string) || "",
              name: (event.name as string) || "",
              arguments: (event.arguments as Record<string, unknown>) || {},
              status: "pending",
            };
            toolCallsMap.set(tc.id, tc);
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsg.id
                  ? { ...m, toolCalls: [...(m.toolCalls || []), tc] }
                  : m,
              ),
            );
          } else if (type === "tool_result") {
            const tcId = (event.id as string) || "";
            const result = (event.content as string) || "";
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsg.id
                  ? {
                      ...m,
                      toolCalls: (m.toolCalls || []).map((tc) =>
                        tc.id === tcId ? { ...tc, result, status: "done" as const } : tc,
                      ),
                    }
                  : m,
              ),
            );
          }
        },
        (err) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsg.id
                ? { ...m, content: `错误: ${err.message}`, isLoading: false }
                : m,
            ),
          );
          setIsStreaming(false);
        },
        () => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantMsg.id ? { ...m, isLoading: false } : m,
            ),
          );
          setIsStreaming(false);
        },
      );

      abortRef.current = ctrl;
    },
    [sessionId, isStreaming],
  );

  const stopStreaming = useCallback(() => {
    abortRef.current?.abort();
    setIsStreaming(false);
  }, []);

  const loadSession = useCallback(async (id: string) => {
    try {
      const detail = await sessionsApi.get(id);
      const loaded: ChatMessage[] = (detail.messages || []).map((m, i) => ({
        id: `${id}-${i}`,
        role: m.role,
        content: m.content,
        toolCall_id: m.tool_call_id,
        name: m.name,
      }));
      setMessages(loaded);
      setSessionId(id);
    } catch {
      // 会话加载失败时清空
    }
  }, []);

  const clearChat = useCallback(() => {
    setMessages([]);
    setSessionId(null);
  }, []);

  return {
    messages,
    isStreaming,
    sessionId,
    sendMessage,
    stopStreaming,
    loadSession,
    clearChat,
    setSessionId,
  };
}