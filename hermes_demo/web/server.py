"""FastAPI 主服务，装配路由与中间件。"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from hermes_demo.agent.loop import AgentLoop
from hermes_demo.config.schema import Config
from hermes_demo.session.manager import SessionManager
from hermes_demo.web.runtime import _runtime
from hermes_demo.web.chat_api import router as chat_router
from hermes_demo.web.sessions_api import router as sessions_router
from hermes_demo.web.travel_api import router as travel_router
from hermes_demo.web.config_api import router as config_router

app = FastAPI(title="Hermes Demo")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def init_runtime(config: Config) -> None:
    """初始化运行时组件：AgentLoop、SessionManager 等。"""
    workspace = config.workspace_path
    _runtime["config"] = config
    _runtime["loop"] = AgentLoop(workspace)
    _runtime["sessions"] = SessionManager(workspace)


# 注册路由
app.include_router(chat_router)
app.include_router(sessions_router)
app.include_router(travel_router)
app.include_router(config_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"ok": "true"}


def run_server(host: str, port: int, config: Config) -> None:
    """启动 FastAPI 服务。"""
    init_runtime(config)

    # 挂载前端静态文件
    web_dist = Path(__file__).resolve().parent.parent.parent / "web" / "dist"
    if web_dist.exists():
        app.mount("/", StaticFiles(directory=str(web_dist), html=True), name="static")

    import uvicorn
    uvicorn.run(app, host=host, port=port, reload=False)