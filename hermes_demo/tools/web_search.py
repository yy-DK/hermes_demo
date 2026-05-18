"""网络搜索工具，通过 httpx 调用 SearXNG 或 DuckDuckGo 等搜索 API。"""

from __future__ import annotations

import json
from typing import Any

import httpx

from hermes_demo.tools.base import Tool


class WebSearchTool(Tool):
    """搜索互联网获取实时信息。

    默认使用 DuckDuckGo Instant Answer API（无需密钥），
    可通过 config.yaml 配置 SearXNG 等自建搜索服务。
    """

    # DuckDuckGo Instant Answer API
    _DDG_URL = "https://api.duckduckgo.com/"

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return "搜索互联网获取实时信息与参考资料"

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
                "max_results": {"type": "integer", "description": "返回结果数量上限，默认5"},
            },
            "required": ["query"],
        }

    async def execute(self, **kwargs: Any) -> str:
        query = kwargs.get("query", "")
        max_results = kwargs.get("max_results", 5)
        if not query:
            return "请提供搜索关键词"

        try:
            results = await self._search_ddg(query, max_results)
            if not results:
                return f"未找到与 \"{query}\" 相关的结果"
            return json.dumps(results, ensure_ascii=False, indent=2)
        except Exception as e:
            return f"搜索失败: {e}"

    async def _search_ddg(self, query: str, max_results: int) -> list[dict[str, str]]:
        """调用 DuckDuckGo Instant Answer API。"""
        params = {
            "q": query,
            "format": "json",
            "no_html": 1,
            "skip_disambig": 1,
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(self._DDG_URL, params=params)
            data = resp.json()

        results = []
        # Abstract（直接答案）
        if data.get("AbstractText"):
            results.append({
                "title": data.get("AbstractTitle", ""),
                "url": data.get("AbstractURL", ""),
                "snippet": data.get("AbstractText", ""),
            })
        # RelatedTopics
        for topic in data.get("RelatedTopics", [])[:max_results]:
            if isinstance(topic, dict) and topic.get("Text"):
                results.append({
                    "title": topic.get("Text", "").split(" - ")[0] if " - " in topic.get("Text", "") else topic.get("Text", ""),
                    "url": topic.get("FirstURL", ""),
                    "snippet": topic.get("Text", ""),
                })
        # Results
        for item in data.get("Results", [])[:max_results]:
            if item.get("Text"):
                results.append({
                    "title": item.get("Text", ""),
                    "url": item.get("FirstURL", ""),
                    "snippet": item.get("Text", ""),
                })

        return results[:max_results]