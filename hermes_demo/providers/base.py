"""模型供应商基类。"""

from __future__ import annotations

from typing import Any, AsyncIterator


class LLMProvider:
    """模型调用抽象基类，定义统一接口。"""

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """非流式调用，返回完整响应。"""
        raise NotImplementedError

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """流式调用，逐块 yield 事件字典。"""
        raise NotImplementedError

    async def chat_with_retry(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """带重试的非流式调用，子类可覆盖重试策略。"""
        return await self.chat(messages, tools=tools)
