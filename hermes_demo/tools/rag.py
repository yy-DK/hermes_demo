"""工具候选召回模块，基于 SQLite FTS5 实现轻量索引与检索。"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hermes_demo.tools.base import Tool


@dataclass
class ToolCard:
    """工具索引卡片，承载召回结果。"""

    name: str
    description: str
    score: float = 0.0
    source: str = "local"
    parameters_summary: str = ""


class ToolRAG:
    """工具候选召回引擎。

    当注册工具数量超过阈值时，不再全量注入上下文，
    而是通过关键词检索召回 Top-K 候选工具。
    使用 trigram 分词支持中文检索，同时保留内存缓存做兜底。
    """

    def __init__(self, index_dir: Path) -> None:
        self.index_dir = index_dir
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.index_dir / "tools.sqlite"
        self._cache: dict[str, ToolCard] = {}
        self._indexed = False
        self._init_db()

    def _init_db(self) -> None:
        """初始化 SQLite FTS5 索引表。"""
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tools_meta (
                    name TEXT PRIMARY KEY,
                    description TEXT,
                    source TEXT,
                    parameters_summary TEXT,
                    use_count INTEGER DEFAULT 0
                )
                """
            )
            # trigram 分词器支持中文子串匹配
            conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS tools_fts USING fts5(
                    name,
                    description,
                    parameters_summary,
                    content='tools_meta',
                    content_rowid='rowid',
                    tokenize='trigram'
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def index_tools(self, tools: list[Tool]) -> None:
        """将工具列表写入索引。"""
        conn = self._connect()
        try:
            conn.execute("DELETE FROM tools_fts")
            conn.execute("DELETE FROM tools_meta")

            for tool in tools:
                params_summary = self._summarize_parameters(tool.parameters)
                conn.execute(
                    """
                    INSERT INTO tools_meta (name, description, source, parameters_summary, use_count)
                    VALUES (?, ?, ?, ?, 0)
                    """,
                    (tool.name, tool.description, tool.source, params_summary),
                )
                conn.execute(
                    """
                    INSERT INTO tools_fts (rowid, name, description, parameters_summary)
                    VALUES ((SELECT rowid FROM tools_meta WHERE name = ?), ?, ?, ?)
                    """,
                    (tool.name, tool.name, tool.description, params_summary),
                )
                self._cache[tool.name] = ToolCard(
                    name=tool.name,
                    description=tool.description,
                    source=tool.source,
                    parameters_summary=params_summary,
                )

            conn.commit()
        finally:
            conn.close()
        self._indexed = True

    def retrieve(self, query: str, k: int = 8) -> list[ToolCard]:
        """根据查询召回 Top-K 候选工具。

        融合关键词匹配分与使用频率权重。
        trigram 检索未命中时退回内存缓存全量返回。
        """
        if not self._indexed or not query.strip():
            return list(self._cache.values())[:k]

        results: list[ToolCard] = []
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT m.name, m.description, m.source, m.parameters_summary, m.use_count,
                       f.rank
                FROM tools_fts f
                JOIN tools_meta m ON f.rowid = m.rowid
                WHERE tools_fts MATCH ?
                ORDER BY f.rank
                LIMIT ?
                """,
                (query, k * 2),
            ).fetchall()

            for row in rows:
                raw_score = -row["rank"]
                freq_weight = min(row["use_count"] / 10.0, 1.0)
                score = min(raw_score / 5.0, 1.0) * 0.7 + freq_weight * 0.3
                results.append(
                    ToolCard(
                        name=row["name"],
                        description=row["description"],
                        score=score,
                        source=row["source"],
                        parameters_summary=row["parameters_summary"],
                    )
                )
        finally:
            conn.close()

        # FTS 未命中时退回内存缓存
        if not results:
            results = list(self._cache.values())

        results.sort(key=lambda c: c.score, reverse=True)
        return results[:k]

    def increment_use(self, tool_name: str) -> None:
        """工具被调用后增加使用计数。"""
        conn = self._connect()
        try:
            conn.execute(
                "UPDATE tools_meta SET use_count = use_count + 1 WHERE name = ?",
                (tool_name,),
            )
            conn.commit()
        finally:
            conn.close()

    def _summarize_parameters(self, parameters: dict[str, Any]) -> str:
        """将参数 schema 压缩为可检索的文本摘要。"""
        props = parameters.get("properties", {})
        if not props:
            return ""
        parts = []
        for pname, pdef in props.items():
            ptype = pdef.get("type", "any")
            pdesc = pdef.get("description", "")
            parts.append(f"{pname}:{ptype}" + (f" {pdesc}" if pdesc else ""))
        return "; ".join(parts)
