"""ToolRAG 召回工具，供模型在对话中主动搜索更多工具。"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from hermes_demo.tools.base import Tool

if TYPE_CHECKING:
    from hermes_demo.tools.rag import ToolRAG


class ToolRAGIndexTool(Tool):
    """模型可调用的工具检索入口，当已有工具不满足需求时主动召回更多候选。"""

    def __init__(self, tool_rag: ToolRAG | None = None) -> None:
        self._tool_rag = tool_rag

    @property
    def name(self) -> str:
        return "search_tools"

    @property
    def description(self) -> str:
        return "当已有工具无法满足用户需求时，通过意图关键词检索更多可用工具。"

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "描述所需工具功能的检索词",
                },
                "top_k": {
                    "type": "integer",
                    "description": "返回候选数量，默认5",
                },
            },
            "required": ["query"],
        }

    async def execute(self, **kwargs: Any) -> str:
        if self._tool_rag is None:
            return "工具检索服务未就绪"
        query = kwargs.get("query", "")
        top_k = kwargs.get("top_k", 5)
        candidates = self._tool_rag.retrieve(query, k=top_k)
        if not candidates:
            return "未找到匹配的工具"
        lines = []
        for c in candidates:
            lines.append(f"- {c.name}（来源: {c.source}）: {c.description}")
            if c.parameters_summary:
                lines.append(f"  参数: {c.parameters_summary}")
        return "\n".join(lines)
