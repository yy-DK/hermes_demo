from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelConfig(BaseSettings):
    provider: str = "openrouter"
    name: str = "openrouter/anthropic/claude-sonnet-4"
    api_key: str = ""
    api_base: str | None = None
    temperature: float = 0.7
    max_tokens: int = 4096
    context_window_tokens: int = 128000


class MemoryConfig(BaseSettings):
    enabled: bool = True
    consolidate_threshold: float = 0.5


class TravelConfig(BaseSettings):
    amap_api_key: str = ""
    amap_js_api_key: str = ""
    database_path: str = "data/travel_plans.db"


class WebConfig(BaseSettings):
    host: str = "127.0.0.1"
    port: int = 9119


class ToolRagConfig(BaseSettings):
    enabled: bool = True
    top_k: int = 8
    tool_threshold: int = 24


class Config(BaseSettings):
    model: ModelConfig = Field(default_factory=ModelConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    travel: TravelConfig = Field(default_factory=TravelConfig)
    web: WebConfig = Field(default_factory=WebConfig)
    tool_rag: ToolRagConfig = Field(default_factory=ToolRagConfig)
    max_iterations: int = 20
    identity: str = "你是一个智能助手。"
    workspace: str = "."

    model_config = SettingsConfigDict(
        env_prefix="HERMES_DEMO__",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @property
    def workspace_path(self) -> Path:
        return Path(self.workspace).expanduser().resolve()


__all__ = [
    "Config",
    "MemoryConfig",
    "ModelConfig",
    "ToolRagConfig",
    "TravelConfig",
    "WebConfig",
]
