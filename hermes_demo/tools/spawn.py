"""子代理工具，创建轻量级子代理执行子任务。"""

from __future__ import annotations

from typing import Any

from hermes_demo.tools.base import Tool


class SpawnTool(Tool):
    """创建子代理执行子任务。

    子代理共享主会话的模型配置和工具注册，
    但拥有独立的上下文窗口，完成后将结果返回主会话。
    """

    @property
    def name(self) -> str:
        return "spawn"

    @property
    def description(self) -> str:
        return "创建子代理执行独立子任务，完成后返回结果摘要"

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "子代理的任务描述"},
                "max_iterations": {"type": "integer", "description": "子代理最大迭代次数，默认3"},
            },
            "required": ["prompt"],
        }

    async def execute(self, **kwargs: Any) -> str:
        prompt = kwargs.get("prompt", "")
        if not prompt:
            return "请提供子代理任务描述"

        # 子代理当前以简化模式运行：直接调用模型一次，返回结果
        # 后续可扩展为完整的 AgentLoop 子实例
        from hermes_demo.config.loader import load_config
        from hermes_demo.providers.litellm_provider import LiteLLMProvider

        config = load_config()
        provider = LiteLLMProvider(
            model=config.model.name,
            api_key=config.model.api_key,
            api_base=config.model.api_base,
            temperature=config.model.temperature,
            max_tokens=min(config.model.max_tokens, 2048),
        )

        messages = [
            {"role": "system", "content": "你是一个专注的子代理，只完成指定任务并返回简洁结果。"},
            {"role": "user", "content": prompt},
        ]

        try:
            response = await provider.chat_with_retry(messages)
            content = response.get("content", "")
            if not content:
                return "子代理未返回有效结果"
            return content
        except Exception as e:
            return f"子代理执行失败: {e}"