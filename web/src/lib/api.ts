/** API 客户端，封装 fetch 与 SSE 流式消费。 */

const API_BASE = "/api";

/** 通用 fetch 封装 */
export async function apiFetch<T = unknown>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `请求失败: ${res.status}`);
  }
  return res.json();
}

/** SSE 流式请求，逐个解析事件并调用回调 */
export function chatStream(
  message: string,
  sessionId: string | null,
  parentSessionId: string | null,
  onEvent: (event: Record<string, unknown>) => void,
  onError?: (err: Error) => void,
  onDone?: () => void,
): AbortController {
  const ctrl = new AbortController();

  fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId, parent_session_id: parentSessionId }),
    signal: ctrl.signal,
  })
    .then(async (res) => {
      if (!res.body) return;
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // 解析 SSE 事件
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";

        for (const part of parts) {
          const lines = part.split("\n");
          let eventType = "text";
          let data = "";
          for (const line of lines) {
            if (line.startsWith("event: ")) eventType = line.slice(7);
            else if (line.startsWith("data: ")) data = line.slice(6);
          }
          if (data) {
            try {
              const parsed = JSON.parse(data);
              onEvent({ type: eventType, ...parsed });
              if (eventType === "done") onDone?.();
            } catch {
              // 忽略解析失败
            }
          }
        }
      }
    })
    .catch((err) => {
      if (err.name !== "AbortError") onError?.(err);
    });

  return ctrl;
}

/** 会话 API */
export const sessionsApi = {
  list: () => apiFetch<SessionSummary[]>("/sessions"),
  get: (id: string) => apiFetch<SessionDetail>(`/sessions/${id}`),
  tree: (id: string) => apiFetch<SessionSummary[]>(`/sessions/${id}/tree`),
  branch: (id: string, parentSessionId: string, messageIndex: number) =>
    apiFetch<{ session_id: string }>(`/sessions/${id}/branch`, {
      method: "POST",
      body: JSON.stringify({ parent_session_id: parentSessionId, message_index: messageIndex }),
    }),
  delete: (id: string) =>
    apiFetch(`/sessions/${id}`, { method: "DELETE" }),
};

/** 旅行 API */
export const travelApi = {
  listPlans: () => apiFetch<TravelPlan[]>("/travel/plans"),
  getPlan: (id: string) => apiFetch<TravelPlan>(`/travel/plans/${id}`),
  createPlan: (data: CreatePlanInput) =>
    apiFetch<TravelPlan>("/travel/plans", { method: "POST", body: JSON.stringify(data) }),
  deletePlan: (id: string) =>
    apiFetch(`/travel/plans/${id}`, { method: "DELETE" }),
  addCandidate: (planId: string, candidate: Record<string, unknown>) =>
    apiFetch(`/travel/plans/${planId}/candidates`, {
      method: "POST",
      body: JSON.stringify(candidate),
    }),
  updateCandidate: (planId: string, candidateId: string, action: string, notes?: string) =>
    apiFetch(`/travel/plans/${planId}/candidates/${candidateId}`, {
      method: "PATCH",
      body: JSON.stringify({ candidate_id: candidateId, action, notes }),
    }),
  generateItinerary: (planId: string) =>
    apiFetch<{ itinerary: string }>("/travel/generate-itinerary", {
      method: "POST",
      body: JSON.stringify({ plan_id: planId }),
    }),
};

/** 配置 API */
export const configApi = {
  get: () => apiFetch<ConfigInfo>("/config"),
  models: () => apiFetch<ModelsInfo>("/config/models"),
};

// ── 类型定义 ──────────────────────────────────────────

export interface SessionSummary {
  session_id: string;
  parent_session_id?: string | null;
  root_session_id?: string | null;
  title?: string | null;
  summary?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface SessionDetail extends SessionSummary {
  messages: Message[];
}

export interface Message {
  role: string;
  content: string;
  timestamp?: string;
  tool_call_id?: string;
  name?: string;
}

export interface TravelPlan {
  plan_id: string;
  destination: string;
  start_date: string;
  end_date: string;
  preferences: string;
  budget: string;
  candidates: TravelCandidate[];
  itinerary: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface TravelCandidate {
  id: string;
  name: string;
  status: "pending" | "accepted" | "rejected";
  notes?: string;
}

export interface CreatePlanInput {
  destination: string;
  start_date?: string;
  end_date?: string;
  preferences?: string;
  budget?: string;
}

export interface ConfigInfo {
  model: {
    provider: string;
    name: string;
    api_base: string | null;
    temperature: number;
    max_tokens: number;
    context_window_tokens: number;
    api_key_set: boolean;
  };
  memory: { enabled: boolean; consolidate_threshold: number };
  travel: { amap_api_key_set: boolean; amap_js_api_key_set: boolean };
  web: { host: string; port: number };
  tool_rag: { enabled: boolean; top_k: number; tool_threshold: number };
  max_iterations: number;
  workspace: string;
}

export interface ModelsInfo {
  providers: {
    name: string;
    prefix: string;
    models: string[];
    env_key: string;
    note?: string;
  }[];
}