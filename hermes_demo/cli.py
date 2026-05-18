"""CLI 入口，支持 web 启动、交互式聊天、会话管理、配置查看。"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from hermes_demo.config.loader import load_config
from hermes_demo.web.server import run_server


def main() -> None:
    import typer

    app = typer.Typer(add_completion=False, help="Hermes Demo CLI")

    @app.command()
    def web(host: str | None = None, port: int | None = None) -> None:
        """启动 Web 服务。"""
        config = load_config()
        run_server(host or config.web.host, port or config.web.port, config)

    @app.command()
    def chat(message: str = typer.Option("", "-m", help="发送单条消息")) -> None:
        """交互式聊天或发送单条消息。"""
        config = load_config()
        workspace = config.workspace_path

        if message:
            # 单条消息模式
            from hermes_demo.agent.loop import AgentLoop
            loop = AgentLoop(workspace)
            result = asyncio.run(loop.run("cli-single", message))
            typer.echo(result)
        else:
            # 交互式聊天
            from hermes_demo.agent.loop import AgentLoop
            from hermes_demo.session.manager import SessionManager
            from rich.console import Console

            console = Console()
            agent = AgentLoop(workspace)
            sessions = SessionManager(workspace)
            session_id = "cli-" + Path.cwd().name

            console.print("[cyan]Hermes Demo CLI[/cyan] — 输入消息开始对话，Ctrl+C 退出")
            console.print(f"会话 ID: {session_id}")

            while True:
                try:
                    user_input = console.input("[bold green]> [/bold green]")
                    if not user_input.strip():
                        continue

                    # 流式输出
                    console.print("[cyan]Assistant:[/cyan]")
                    full_text = ""
                    async_gen = agent.run_stream(session_id, user_input.strip())

                    async def stream():
                        nonlocal full_text
                        async for event in async_gen:
                            if event["type"] == "text":
                                content = event.get("content", "")
                                if content:
                                    console.print(content, end="")
                                    full_text += content
                            elif event["type"] == "tool_call":
                                name = event.get("name", "")
                                console.print(f"\n[yellow]🔧 {name}[/yellow]", end="")
                            elif event["type"] == "tool_result":
                                console.print(" ✓", end="")
                            elif event["type"] == "done":
                                console.print()  # 换行
                            elif event["type"] == "error":
                                console.print(f"\n[red]错误: {event.get('content', '')}[/red]")

                    asyncio.run(stream())

                except KeyboardInterrupt:
                    console.print("\n[cyan]再见！[/cyan]")
                    break

    @app.command(name="sessions")
    def sessions_cmd() -> None:
        """查看会话列表。"""
        config = load_config()
        from hermes_demo.session.manager import SessionManager
        from rich.console import Console
        from rich.table import Table

        console = Console()
        sm = SessionManager(config.workspace_path)
        sessions = sm.list_sessions()

        if not sessions:
            console.print("[yellow]暂无会话[/yellow]")
            return

        table = Table(title="会话列表")
        table.add_column("ID", style="cyan")
        table.add_column("标题")
        table.add_column("根节点", style="dim")
        table.add_column("父节点", style="dim")
        table.add_column("更新时间", style="green")

        for s in sessions:
            table.add_row(
                s.get("session_id", ""),
                s.get("title") or "—",
                s.get("root_session_id") or "—",
                s.get("parent_session_id") or "—",
                s.get("updated_at", ""),
            )

        console.print(table)

    @app.command()
    def config() -> None:
        """查看当前配置。"""
        cfg = load_config()
        typer.echo(cfg.model_dump_json(indent=2, exclude_none=True))

    app()