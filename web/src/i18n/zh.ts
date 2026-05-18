/** 中文语言包。 */

import type { I18nDict } from "./types";

const zh: I18nDict = {
  nav: { chat: "对话", sessions: "会话", travel: "旅行", config: "配置" },
  chat: {
    placeholder: "输入消息…",
    send: "发送",
    stop: "停止",
    newChat: "新对话",
    toolStatus: "工具状态",
    sessionTree: "会话树",
    toolRecall: "工具召回",
    mcpAccess: "MCP 接入",
    memoryConsolidation: "记忆整合",
  },
  sessions: {
    title: "会话列表",
    empty: "暂无会话",
    branch: "分支",
    delete: "删除",
    load: "加载",
  },
  travel: {
    title: "旅行计划",
    create: "创建计划",
    destination: "目的地",
    startDate: "开始日期",
    endDate: "结束日期",
    preferences: "偏好",
    budget: "预算",
    candidates: "候选地点",
    accept: "接受",
    reject: "拒绝",
    generate: "生成行程",
    itinerary: "行程安排",
    noPlans: "暂无旅行计划",
    delete: "删除",
  },
  config: {
    title: "系统配置",
    provider: "供应商",
    model: "模型",
    apiKey: "API 密钥",
    apiBase: "API 地址",
    temperature: "温度",
    maxTokens: "最大令牌数",
    contextWindow: "上下文窗口",
    memoryEnabled: "记忆启用",
    toolRagEnabled: "工具召回启用",
    topK: "Top-K",
    supportedModels: "支持的模型",
  },
};

export default zh;