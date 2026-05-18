/** English language pack. */

import type { I18nDict } from "./types";

const en: I18nDict = {
  nav: { chat: "Chat", sessions: "Sessions", travel: "Travel", config: "Config" },
  chat: {
    placeholder: "Type a message…",
    send: "Send",
    stop: "Stop",
    newChat: "New Chat",
    toolStatus: "Tool Status",
    sessionTree: "Session Tree",
    toolRecall: "Tool Recall",
    mcpAccess: "MCP Access",
    memoryConsolidation: "Memory Consolidation",
  },
  sessions: {
    title: "Sessions",
    empty: "No sessions yet",
    branch: "Branch",
    delete: "Delete",
    load: "Load",
  },
  travel: {
    title: "Travel Plans",
    create: "Create Plan",
    destination: "Destination",
    startDate: "Start Date",
    endDate: "End Date",
    preferences: "Preferences",
    budget: "Budget",
    candidates: "Candidates",
    accept: "Accept",
    reject: "Reject",
    generate: "Generate Itinerary",
    itinerary: "Itinerary",
    noPlans: "No travel plans yet",
    delete: "Delete",
  },
  config: {
    title: "Configuration",
    provider: "Provider",
    model: "Model",
    apiKey: "API Key",
    apiBase: "API Base",
    temperature: "Temperature",
    maxTokens: "Max Tokens",
    contextWindow: "Context Window",
    memoryEnabled: "Memory Enabled",
    toolRagEnabled: "Tool RAG Enabled",
    topK: "Top-K",
    supportedModels: "Supported Models",
  },
};

export default en;