/** 国际化类型定义。 */

export type Locale = "zh" | "en";

export interface I18nDict {
  // 导航
  nav: { chat: string; sessions: string; travel: string; config: string };
  // 聊天
  chat: {
    placeholder: string;
    send: string;
    stop: string;
    newChat: string;
    toolStatus: string;
    sessionTree: string;
    toolRecall: string;
    mcpAccess: string;
    memoryConsolidation: string;
  };
  // 会话
  sessions: {
    title: string;
    empty: string;
    branch: string;
    delete: string;
    load: string;
  };
  // 旅行
  travel: {
    title: string;
    create: string;
    destination: string;
    startDate: string;
    endDate: string;
    preferences: string;
    budget: string;
    candidates: string;
    accept: string;
    reject: string;
    generate: string;
    itinerary: string;
    noPlans: string;
    delete: string;
  };
  // 配置
  config: {
    title: string;
    provider: string;
    model: string;
    apiKey: string;
    apiBase: string;
    temperature: string;
    maxTokens: string;
    contextWindow: string;
    memoryEnabled: string;
    toolRagEnabled: string;
    topK: string;
    supportedModels: string;
  };
}