"""LiteLLM 统一模型网关，收敛多家供应商协议为统一内部接口。"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, AsyncIterator

import litellm


class LiteLLMProvider:
    """基于 litellm 的统一模型接入层。

    支持 OpenAI、OpenRouter、Kimi、Qwen 等供应商，
    模型名遵循 litellm 约定（如 openrouter/anthropic/claude-sonnet-4）。
    """

    # 瞬态错误标记，命中时触发重试
    _TRANSIENT_MARKERS = (
        "429", "rate limit", "500", "502", "503", "504",
        "overloaded", "timeout", "timed out", "connection",
        "server error", "temporarily unavailable",
    )
    _RETRY_DELAYS = (1, 2, 4)

    def __init__(
        self,
        model: str,
        api_key: str = "",
        api_base: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.model = model
        self.api_key = api_key
        self.api_base = api_base
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.extra_headers = extra_headers

    def _build_kwargs(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        stream: bool = False,
    ) -> dict[str, Any]:
        """构建 litellm.acompletion 调用参数。"""
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": self._sanitize_messages(messages),
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": stream,
        }
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if self.api_base:
            kwargs["api_base"] = self.api_base
        if self.extra_headers:
            kwargs["extra_headers"] = self.extra_headers
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        return kwargs

    @staticmethod
    def _sanitize_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """清洗消息，只保留白名单字段。"""
        allowed = {"role", "content", "tool_calls", "tool_call_id", "name"}
        cleaned = []
        for msg in messages:
            item = {k: v for k, v in msg.items() if k in allowed}
            cleaned.append(item)
        return cleaned

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """非流式调用，返回完整响应。"""
        kwargs = self._build_kwargs(messages, tools=tools, stream=False)
        try:
            response = await litellm.acompletion(**kwargs)
            return self._parse_response(response)
        except Exception as e:
            return {"role": "assistant", "content": f"模型调用异常: {e}", "tool_calls": [], "finish_reason": "error"}

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """流式调用，逐块 yield 事件字典。

        事件格式：
        - {"type": "text", "content": "..."} — 文本增量
        - {"type": "tool_call", "id": "...", "name": "...", "arguments": "..."} — 工具调用
        - {"type": "done", "finish_reason": "..."} — 结束
        - {"type": "error", "content": "..."} — 错误
        """
        kwargs = self._build_kwargs(messages, tools=tools, stream=True)
        try:
            response = await litellm.acompletion(**kwargs)
            # 聚合 tool_calls（流式中 tool_calls 分多个 chunk 到达）
            pending_tool_calls: dict[str, dict[str, Any]] = {}

            async for chunk in response:
                delta = chunk.choices[0].delta if chunk.choices else None
                finish_reason = chunk.choices[0].finish_reason if chunk.choices else None

                if delta is None:
                    continue

                # 文本增量
                if delta.content:
                    yield {"type": "text", "content": delta.content}

                # tool_calls 增量聚合
                if hasattr(delta, "tool_calls") and delta.tool_calls:
                    for tc in delta.tool_calls:
                        tc_id = tc.id or ""
                        idx = tc.index if hasattr(tc, "index") else 0
                        key = f"{tc_id}_{idx}"
                        if key not in pending_tool_calls:
                            pending_tool_calls[key] = {
                                "id": tc_id,
                                "name": getattr(tc.function, "name", "") if hasattr(tc, "function") else "",
                                "arguments": "",
                            }
                        if hasattr(tc, "function") and tc.function:
                            if tc.function.name:
                                pending_tool_calls[key]["name"] = tc.function.name
                            if tc.function.arguments:
                                pending_tool_calls[key]["arguments"] += tc.function.arguments

                # 结束信号
                if finish_reason:
                    # 先输出聚合好的 tool_calls
                    for tc_data in pending_tool_calls.values():
                        yield {"type": "tool_call", **tc_data}
                    yield {"type": "done", "finish_reason": finish_reason}
                    return

            # 流结束但无 finish_reason
            for tc_data in pending_tool_calls.values():
                yield {"type": "tool_call", **tc_data}
            yield {"type": "done", "finish_reason": "stop"}

        except Exception as e:
            yield {"type": "error", "content": str(e)}

    async def chat_with_retry(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """带重试的非流式调用。"""
        last_error = ""
        for delay in self._RETRY_DELAYS:
            result = await self.chat(messages, tools=tools)
            if result.get("finish_reason") != "error":
                return result
            error_content = result.get("content", "")
            if not self._is_transient(error_content):
                return result
            last_error = error_content
            await asyncio.sleep(delay)
        # 重试用尽，最后一次调用
        return await self.chat(messages, tools=tools)

    def _is_transient(self, error_msg: str) -> bool:
        """判断是否为瞬态错误。"""
        lower = error_msg.lower()
        return any(marker in lower for marker in self._TRANSIENT_MARKERS)

    @staticmethod
    def _parse_response(response: Any) -> dict[str, Any]:
        """将 litellm 响应解析为统一格式。"""
        content = ""
        tool_calls: list[dict[str, Any]] = []
        finish_reason = "stop"

        # 合并多 choice（某些供应商将 content 和 tool_calls 分散在不同 choice 中）
        for ch in response.choices:
            msg = ch.message
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    args = {}
                    if hasattr(tc, "function") and tc.function:
                        raw_args = tc.function.arguments or "{}"
                        try:
                            args = json.loads(raw_args)
                        except json.JSONDecodeError:
                            args = {"_raw": raw_args}
                    tool_calls.append({
                        "id": tc.id or "",
                        "type": "function",
                        "function": {
                            "name": tc.function.name if hasattr(tc, "function") and tc.function else "",
                            "arguments": args,
                        },
                    })
                if ch.finish_reason in ("tool_calls", "stop"):
                    finish_reason = ch.finish_reason
            if not content and msg.content:
                content = msg.content

        return {
            "role": "assistant",
            "content": content,
            "tool_calls": tool_calls,
            "finish_reason": finish_reason,
        }
