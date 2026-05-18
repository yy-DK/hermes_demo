from __future__ import annotations

from pathlib import Path
from typing import Any

from hermes_demo.tools.base import Tool


class FileReadTool(Tool):
    def __init__(self, workspace: Path):
        self.workspace = workspace

    @property
    def name(self) -> str:
        return "file_read"

    @property
    def description(self) -> str:
        return "Read a local file from workspace."

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
            },
            "required": ["path"],
        }

    async def execute(self, **kwargs: Any) -> str:
        target = (self.workspace / kwargs.get("path", "")).resolve()
        if not target.exists():
            return "Error: file not found"
        return target.read_text(encoding="utf-8")
