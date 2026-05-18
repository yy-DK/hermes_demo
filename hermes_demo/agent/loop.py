"""智能体核心循环，负责对话迭代、工具调用、记忆整合与事件流输出。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, AsyncIterator

from hermes_demo.agent.memory import MemoryConsolidator, MemoryStore
from hermes_demo.agent.context import ContextBuilder
from hermes_demo.agent.skills import SkillsLoader
from hermes_demo.config.loader import load_config
from hermes_demo.providers.litellm_provider import LiteLLMProvider
from hermes_demo.session.manager import SessionManager
from hermes_demo.tools.registry import ToolRegistry
from hermes_demo.tools.rag import ToolRAG
from hermes_demo.tools.web_search import WebSearchTool
from hermes_demo.tools.file_read import FileReadTool
from hermes_demo.tools.spawn import SpawnTool
from hermes_demo.tools.search_tools import ToolRAGIndexTool


class AgentLoop:
    """智能体主循环。

    流程：构建上下文 → 调用模型 → 处理 tool_call → 迭代直到无工具调用或达到上限。
    每次迭代产出 SSE 事件，供 Web 和 CLI 消费。
    """

    def __init__(self, workspace: Path) -> None:
        self.config = load_config()
        self.workspace = workspace
        self.provider = LiteLLMProvider(
            model=self.config.model.name,
            api_key=self.config.model.api_key,
            api_base=self.config.model.api_base,
            temperature=self.config.model.temperature,
            max_tokens=self.config.model.max_tokens,
        )
        self.sessions = SessionManager(workspace)
        self.memory = MemoryStore(workspace)
        self.consolidator = MemoryConsolidator(self.memory)
        self.skills = SkillsLoader(workspace)
        self.tools = ToolRegistry()
        self.tool_rag = ToolRAG(workspace / "data" / "tool_index")
        self.context = ContextBuilder(
            workspace=workspace,
            identity=self.config.identity,
            max_tokens=self.config.model.context_window_tokens,
        )
        self._register_tools()

    def _register_tools(self) -> None:
        self.tools.register(WebSearchTool())
        self.tools.register(FileReadTool(self.workspace))
        self.tools.register(SpawnTool())
        self.tool_rag.index_tools(list(self.tools._tools.values()))
        self.tools.register(ToolRAGIndexTool(self.tool_rag))

    def _tool_context(self, query: str) -> str:
        candidates = self.tool_rag.retrieve(query, k=self.config.tool_rag.top_k)
        if not candidates:
            return ""
        return "\n".join(f"- {item.name}: {item.description}" for item in candidates)

    async def run_stream(
        self,
        session_id: str,
        user_message: str,
        parent_session_id: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """流式运行智能体循环，逐个 yield SSE 事件。

        事件类型：text / tool_call / tool_result / done / error
        """
        session = self.sessions.get_or_create(session_id, parent_session_id=parent_session_id)
        self.sessions.add_message(session_id, "user", user_message)
        yield {"type": "text", "content": ""}

        # 记忆预取：当会话消息数超过阈值时触发整合
        if self.config.memory.enabled and self.consolidator.should_consolidate(session):
            await self._consolidate(session)

        tool_context = self._tool_context(user_message)
        messages = self.context.build_messages(session.messages, user_message, tool_context=tool_context)

        for iteration in range(self.config.max_iterations):
            # 调用模型（流式）
            assistant_content = ""
            tool_calls_buffer: list[dict[str, Any]] = []

            async for event in self.provider.chat_stream(messages, tools=self.tools.get_definitions()):
                if event["type"] == "text":
                    assistant_content += event["content"]
                    yield {"type": "text", "content": event["content"]}
                elif event["type"] == "tool_call":
                    tool_calls_buffer.append(event)
                elif event["type"] == "error":
                    yield event
                    yield {"type": "done", "finish_reason": "error"}
                    return

            # 将助手消息落盘
            assistant_msg: dict[str, Any] = {"role": "assistant", "content": assistant_content}
            if tool_calls_buffer:
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {"name": tc["name"], "arguments": tc["arguments"]},
                    }
                    for tc in tool_calls_buffer
                ]
            messages.append(assistant_msg)
            self.sessions.add_message(session_id, "assistant", assistant_content)

            # 无工具调用则结束循环
            if not tool_calls_buffer:
                yield {"type": "done", "finish_reason": "stop"}
                break

            # 执行工具调用
            for tc in tool_calls_buffer:
                tool_name = tc["name"]
                tool_args = tc["arguments"] if isinstance(tc["arguments"], dict) else {}
                yield {"type": "tool_call", "id": tc["id"], "name": tool_name, "arguments": tool_args}

                result = await self.tools.execute(tool_name, tool_args)
                yield {"type": "tool_result", "id": tc["id"], "name": tool_name, "content": result}

                # 工具结果加入消息上下文
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result,
                })
                self.sessions.add_message(session_id, "tool", result, tool_call_id=tc["id"], name=tool_name)

                # 更新工具使用计数
                self.tool_rag.increment_use(tool_name)

        else:
            # 达到最大迭代次数
            yield {"type": "done", "finish_reason": "max_iterations"}

    async def run(
        self,
        session_id: str,
        user_message: str,
        parent_session_id: str | None = None,
    ) -> str:
        """非流式运行，收集所有文本后返回完整内容。"""
        full_content = ""
        async for event in self.run_stream(session_id, user_message, parent_session_id):
            if event["type"] == "text":
                full_content += event.get("content", "")
        return full_content

    async def _consolidate(self, session: Any) -> None:
        """触发记忆整合，失败时不阻塞主流程。"""
        try:
            # 取最近一段稳定边界的历史消息
            boundary = max(session.last_consolidated, len(session.messages) - 10)
            segment = session.messages[session.last_consolidated:boundary]
            if not segment:
                return

            # 将消息段序列化为文本供模型摘要
            segment_text = json.dumps(segment, ensure_ascii=False)
            summary_prompt = [
                {"role": "system", "content": "请对以下对话片段进行摘要，提取关键信息。输出格式：\n1. history_entry: 一段历史日志\n2. memory_update: 需要更新到长期记忆的内容（如无更新则留空）"},
                {"role": "user", "content": segment_text},
            ]
            response = await self.provider.chat_with_retry(summary_prompt)
            result_text = response.get("content", "")

            # 解析模型输出
            history_entry = ""
            memory_update = ""
            for line in result_text.splitlines():
                if line.startswith("1. history_entry:"):
                    history_entry = line[len("1. history_entry:"):].strip()
                elif line.startswith("2. memory_update:"):
                    memory_update = line[len("2. memory_update:"):].strip()

            if history_entry:
                self.memory.append_history(history_entry)
            if memory_update:
                self.memory.write(memory_update)

            session.last_consolidated = boundary
            self.sessions.save(session)
        except Exception:
            # 整合失败退化为原始归档，不阻塞主流程
            pass