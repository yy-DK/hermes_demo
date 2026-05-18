from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from hermes_demo.utils.helpers import ensure_dir, safe_filename


@dataclass
class Session:
    session_id: str
    parent_session_id: str | None = None
    root_session_id: str | None = None
    title: str | None = None
    summary: str | None = None
    messages: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)
    last_consolidated: int = 0


class SessionManager:
    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.sessions_dir = ensure_dir(workspace / "data" / "sessions")
        self._cache: dict[str, Session] = {}

    def _path(self, session_id: str) -> Path:
        return self.sessions_dir / f"{safe_filename(session_id)}.jsonl"

    def get_or_create(self, session_id: str, parent_session_id: str | None = None) -> Session:
        if session_id in self._cache:
            return self._cache[session_id]

        loaded = self.load(session_id)
        if loaded:
            self._cache[session_id] = loaded
            return loaded

        session = Session(
            session_id=session_id,
            parent_session_id=parent_session_id,
            root_session_id=parent_session_id or session_id,
        )
        self._cache[session_id] = session
        return session

    def add_message(self, session_id: str, role: str, content: str, **extra: Any) -> None:
        session = self.get_or_create(session_id)
        session.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            **extra,
        })
        session.updated_at = datetime.now().isoformat()
        self.save(session)

    def save(self, session: Session) -> None:
        path = self._path(session.session_id)
        payload = [{
            "_type": "metadata",
            "session_id": session.session_id,
            "parent_session_id": session.parent_session_id,
            "root_session_id": session.root_session_id,
            "title": session.title,
            "summary": session.summary,
            "created_at": session.created_at,
            "updated_at": session.updated_at,
            "metadata": session.metadata,
            "last_consolidated": session.last_consolidated,
        }]
        payload.extend(session.messages)
        path.write_text("\n".join(__import__("json").dumps(x, ensure_ascii=False) for x in payload) + "\n", encoding="utf-8")
        self._cache[session.session_id] = session

    def load(self, session_id: str) -> Session | None:
        path = self._path(session_id)
        if not path.exists():
            return None

        metadata: dict[str, Any] = {}
        messages: list[dict[str, Any]] = []
        for raw in path.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            data = __import__("json").loads(raw)
            if data.get("_type") == "metadata":
                metadata = data
            else:
                messages.append(data)

        return Session(
            session_id=session_id,
            parent_session_id=metadata.get("parent_session_id"),
            root_session_id=metadata.get("root_session_id") or session_id,
            title=metadata.get("title"),
            summary=metadata.get("summary"),
            messages=messages,
            created_at=metadata.get("created_at") or datetime.now().isoformat(),
            updated_at=metadata.get("updated_at") or datetime.now().isoformat(),
            metadata=metadata.get("metadata") or {},
            last_consolidated=metadata.get("last_consolidated", 0),
        )

    def list_sessions(self) -> list[dict[str, Any]]:
        sessions = []
        for path in self.sessions_dir.glob("*.jsonl"):
            try:
                first = path.read_text(encoding="utf-8").splitlines()[0]
                data = __import__("json").loads(first)
                if data.get("_type") == "metadata":
                    sessions.append({
                        "session_id": data.get("session_id"),
                        "parent_session_id": data.get("parent_session_id"),
                        "root_session_id": data.get("root_session_id"),
                        "title": data.get("title"),
                        "summary": data.get("summary"),
                        "created_at": data.get("created_at"),
                        "updated_at": data.get("updated_at"),
                    })
            except Exception:
                continue
        return sorted(sessions, key=lambda x: x.get("updated_at", ""), reverse=True)

    def get_tree(self) -> list[dict[str, Any]]:
        return self.list_sessions()
