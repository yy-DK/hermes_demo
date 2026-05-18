"""Config API，配置查看与更新接口。"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from hermes_demo.web.runtime import _runtime

router = APIRouter(prefix="/api/config", tags=["config"])


@router.get("")
def get_config() -> JSONResponse:
    """获取当前配置（隐藏敏感信息）。"""
    config = _runtime.get("config")
    if not config:
        return JSONResponse(status_code=500, content={"detail": "服务未初始化"})
    return JSONResponse(content={
        "model": {
            "provider": config.model.provider,
            "name": config.model.name,
            "api_base": config.model.api_base,
            "temperature": config.model.temperature,
            "max_tokens": config.model.max_tokens,
            "context_window_tokens": config.model.context_window_tokens,
            "api_key_set": bool(config.model.api_key),
        },
        "memory": {
            "enabled": config.memory.enabled,
            "consolidate_threshold": config.memory.consolidate_threshold,
        },
        "travel": {
            "amap_api_key_set": bool(config.travel.amap_api_key),
            "amap_js_api_key_set": bool(config.travel.amap_js_api_key),
        },
        "web": {
            "host": config.web.host,
            "port": config.web.port,
        },
        "tool_rag": {
            "enabled": config.tool_rag.enabled,
            "top_k": config.tool_rag.top_k,
            "tool_threshold": config.tool_rag.tool_threshold,
        },
        "max_iterations": config.max_iterations,
        "workspace": config.workspace,
    })


@router.get("/models")
def list_supported_models() -> JSONResponse:
    """列出支持的模型供应商和示例模型名。"""
    return JSONResponse(content={
        "providers": [
            {
                "name": "OpenRouter",
                "prefix": "openrouter/",
                "models": [
                    "openrouter/anthropic/claude-sonnet-4",
                    "openrouter/openai/gpt-4o",
                    "openrouter/google/gemini-2.5-pro",
                ],
                "env_key": "OPENROUTER_API_KEY",
            },
            {
                "name": "OpenAI",
                "prefix": "openai/",
                "models": [
                    "openai/gpt-4o",
                    "openai/gpt-4o-mini",
                ],
                "env_key": "OPENAI_API_KEY",
            },
            {
                "name": "Kimi (Moonshot)",
                "prefix": "openai/",
                "models": [
                    "openai/moonshot-v1-128k",
                ],
                "env_key": "MOONSHOT_API_KEY",
                "note": "需配合 api_base 使用",
            },
            {
                "name": "Qwen (DashScope)",
                "prefix": "openai/",
                "models": [
                    "openai/qwen-max",
                    "openai/qwen-plus",
                ],
                "env_key": "DASHSCOPE_API_KEY",
                "note": "需配合 api_base 使用",
            },
        ],
    })