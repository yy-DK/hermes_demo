from __future__ import annotations

from datetime import datetime
from pathlib import Path

from hermes_demo.utils.helpers import ensure_dir


class MemoryStore:
    def __init__(self, workspace: Path):
        self.memory_dir = ensure_dir(workspace / "data" / "memory")
        self.memory_file = self.memory_dir / "MEMORY.md"
        self.history_file = self.memory_dir / "HISTORY.md"

    def read_memory(self) -> str:
        return self.memory_file.read_text(encoding="utf-8") if self.memory_file.exists() else ""

    def write_memory(self, content: str) -> None:
        self.memory_file.write_text(content, encoding="utf-8")

    def append_history(self, entry: str) -> None:
        with open(self.history_file, "a", encoding="utf-8") as f:
            f.write(entry.rstrip() + "\n\n")

    def search_history(self, query: str) -> list[str]:
        if not self.history_file.exists():
            return []
        text = self.history_file.read_text(encoding="utf-8")
        hits = []
        for block in text.split("\n\n"):
            if query.lower() in block.lower():
                hits.append(block.strip())
        return hits

    def build_context(self) -> str:
        memory = self.read_memory().strip()
        return f"## Long-term Memory\n{memory}" if memory else ""


class MemoryConsolidator:
    def __init__(self, store: MemoryStore, threshold: int = 16000):
        self.store = store
        self.threshold = threshold

    def should_consolidate(self, token_count: int) -> bool:
        return token_count >= self.threshold

    async def consolidate(self, session_messages: list[dict], summary: str, memory_update: str) -> None:
        stamp = datetime.now().strftime("[%Y-%m-%d %H:%M]")
        self.store.append_history(f"{stamp} {summary}")
        if memory_update.strip():
            self.store.write_memory(memory_update)
