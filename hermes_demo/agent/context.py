from __future__ import annotations

from pathlib import Path
from typing import Any

from hermes_demo.agent.memory import MemoryStore
from hermes_demo.agent.skills import SkillsLoader


class ContextBuilder:
    def __init__(self, workspace: Path, identity: str = "你是一个智能助手。", max_tokens: int = 128000):
        self.workspace = workspace
        self.identity = identity
        self.max_tokens = max_tokens
        self.memory = MemoryStore(workspace)
        self.skills = SkillsLoader(workspace)

    def build_system_prompt(self, active_skills: list[str] | None = None, tool_context: str = "") -> str:
        parts = [self.identity]
        memory = self.memory.build_context()
        if memory:
            parts.append(memory)
        if active_skills:
            loaded = self.skills.load_skills_for_context(active_skills)
            if loaded:
                parts.append(f"## Active Skills\n\n{loaded}")
        if tool_context:
            parts.append(f"## Available Tools\n\n{tool_context}")
        return "\n\n---\n\n".join(parts)

    def estimate_tokens(self, messages: list[dict[str, Any]]) -> int:
        chars = sum(len(str(m.get("content", ""))) for m in messages)
        return max(1, chars // 4)

    def trim_history(self, messages: list[dict[str, Any]], budget: int | None = None) -> list[dict[str, Any]]:
        budget = budget or int(self.max_tokens * 0.75)
        result = list(messages)
        while result and self.estimate_tokens(result) > budget:
            result.pop(0)
        return result

    def build_messages(
        self,
        history: list[dict[str, Any]],
        user_message: str,
        active_skills: list[str] | None = None,
        tool_context: str = "",
    ) -> list[dict[str, Any]]:
        trimmed = self.trim_history(history)
        system_prompt = self.build_system_prompt(active_skills=active_skills, tool_context=tool_context)
        return [
            {"role": "system", "content": system_prompt},
            *trimmed,
            {"role": "user", "content": user_message},
        ]
