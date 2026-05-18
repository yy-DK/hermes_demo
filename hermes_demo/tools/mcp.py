"""MCP 工具包装，将 MCP server 的工具统一封装为标准 Tool 对象。"""

from __future__ import annotations

import json
from typing import Any

import httpx

from hermes_demo.tools.base import Tool


class MCPTool(Tool):
    """将 MCP server 提供的工具包装为标准 Tool。

    通过 HTTP SSE 协议与 MCP server 通信，
    调用工具时发送 JSON-RPC 请求并解析响应。
    """

    def __init__(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any] | None = None,
        server_url: str = "",
    ) -> None:
        self._name = name
        self._description = description
        self._parameters = parameters or {"type": "object", "properties": {}}
        self._server_url = server_url

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def source(self) -> str:
        return "mcp"

    @property
    def parameters(self) -> dict[str, Any]:
        return self._parameters

    async def execute(self, **kwargs: Any) -> str:
        if not self._server_url:
            return f"MCP 工具 {self._name} 未配置服务地址"

        # JSON-RPC 2.0 调用 MCP server
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": self._name,
                "arguments": kwargs,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    self._server_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                data = resp.json()

            # 解析 JSON-RPC 响应
            if "error" in data:
                return f"MCP 调用错误: {data['error'].get('message', str(data['error']))}"

            result = data.get("result", {})
            # MCP 结果可能是 content 数组或直接文本
            if isinstance(result, dict) and "content" in result:
                contents = result["content"]
                if isinstance(contents, list):
                    return "\n".join(
                        c.get("text", str(c)) if isinstance(c, dict) else str(c)
                        for c in contents
                    )
                return str(contents)

            return json.dumps(result, ensure_ascii=False) if isinstance(result, dict) else str(result)

        except httpx.TimeoutException:
            return f"MCP 工具 {self._name} 调用超时"
        except Exception as e:
            return f"MCP 工具 {self._name} 调用失败: {e}"


class MCPConnector:
    """连接 MCP server，拉取工具列表并包装为 MCPTool 对象。"""

    def __init__(self, server_url: str) -> None:
        self.server_url = server_url

    async def list_tools(self) -> list[MCPTool]:
        """从 MCP server 获取可用工具列表。"""
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {},
        }

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    self.server_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                data = resp.json()

            if "error" in data:
                return []

            tools_data = data.get("result", {}).get("tools", [])
            return [
                MCPTool(
                    name=t.get("name", ""),
                    description=t.get("description", ""),
                    parameters=t.get("inputSchema", {"type": "object", "properties": {}}),
                    server_url=self.server_url,
                )
                for t in tools_data
            ]
        except Exception:
            return []