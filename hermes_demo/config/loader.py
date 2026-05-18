from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from hermes_demo.config.schema import Config


DEFAULT_CONFIG_PATH = Path("config.yaml")
DEFAULT_ENV_PATH = Path(".env")


def _load_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _merge_env(config: dict[str, Any]) -> dict[str, Any]:
    model = config.setdefault("model", {})
    travel = config.setdefault("travel", {})

    model.setdefault("api_key", os.getenv("HERMES_DEMO__MODEL__API_KEY") or os.getenv("OPENROUTER_API_KEY", ""))
    model.setdefault("api_base", os.getenv("HERMES_DEMO__MODEL__API_BASE") or None)
    travel.setdefault("amap_api_key", os.getenv("HERMES_DEMO__TRAVEL__AMAP_API_KEY") or os.getenv("AMAP_MAPS_API_KEY", ""))
    travel.setdefault("amap_js_api_key", os.getenv("HERMES_DEMO__TRAVEL__AMAP_JS_API_KEY") or os.getenv("AMAP_JS_API_KEY", ""))
    return config


def load_config(config_path: str | Path = DEFAULT_CONFIG_PATH, env_path: str | Path = DEFAULT_ENV_PATH) -> Config:
    config_path = Path(config_path)
    env_path = Path(env_path)

    env_values = _load_env_file(env_path)
    for key, value in env_values.items():
        os.environ.setdefault(key, value)

    raw: dict[str, Any] = {}
    if config_path.exists():
        loaded = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            raw = loaded

    raw = _merge_env(raw)
    return Config(**raw)


def save_config(config: Config, config_path: str | Path = DEFAULT_CONFIG_PATH) -> None:
    config_path = Path(config_path)
    data = config.model_dump()
    config_path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
