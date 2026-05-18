"""Chat API，SSE 流式对话接口。"""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from hermes_demo.web.models import ChatRequest

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("")
async def chat(req: ChatRequest, request: Request) -> StreamingResponse:
    """SSE 流式对话接口。

    事件格式（text/event-stream）：
    - event: text      data: {"content": "..."}
    - event: tool_call data: {"id": "...", "name": "...", "arguments": {...}}
    - event: tool_result data: {"id": "...", "name": "...", "content": "..."}
    - event: done      data: {"finish_reason": "..."}
    - event: error     data: {"content": "..."}
    """
    from hermes_demo.web.runtime import _runtime

    agent_loop = _runtime.get("loop")
    if not agent_loop:
        return StreamingResponse(
            _error_event("服务未初始化"),
            media_type="text/event-stream",
        )

    async def event_stream():
        try:
            async for event in agent_loop.run_stream(
                session_id=req.session_id,
                user_message=req.message,
                parent_session_id=req.parent_session_id,
            ):
                # 检查客户端是否断开
                if await request.is_disconnected():
                    break

                event_type = event.get("type", "text")
                data = json.dumps(event, ensure_ascii=False)
                yield f"event: {event_type}\ndata: {data}\n\n"
        except Exception as e:
            error_data = json.dumps({"content": str(e)}, ensure_ascii=False)
            yield f"event: error\ndata: {error_data}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


async def _error_event(msg: str):
    """生成错误 SSE 事件。"""
    import json
    data = json.dumps({"content": msg}, ensure_ascii=False)
    yield f"event: error\ndata: {data}\n\n"