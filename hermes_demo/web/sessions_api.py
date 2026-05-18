"""Sessions API，会话列表、详情、树、分支接口。"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from hermes_demo.web.runtime import _runtime

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("")
def list_sessions() -> list[dict]:
    """列出所有会话。"""
    sessions = _runtime.get("sessions")
    if not sessions:
        return []
    return sessions.list_sessions()


@router.get("/{session_id}")
def get_session(session_id: str) -> JSONResponse:
    """获取单个会话详情。"""
    sessions = _runtime.get("sessions")
    if not sessions:
        return JSONResponse(status_code=500, content={"detail": "服务未初始化"})
    session = sessions.load(session_id)
    if session is None:
        return JSONResponse(status_code=404, content={"detail": "会话不存在"})
    return JSONResponse(content={
        "session_id": session.session_id,
        "parent_session_id": session.parent_session_id,
        "root_session_id": session.root_session_id,
        "title": session.title,
        "summary": session.summary,
        "messages": session.messages,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
    })


@router.get("/{session_id}/tree")
def get_session_tree(session_id: str) -> list[dict]:
    """获取以指定会话为根的会话树。"""
    sessions = _runtime.get("sessions")
    if not sessions:
        return []
    all_sessions = sessions.list_sessions()
    # 筛选同一根节点下的所有会话
    tree = [
        s for s in all_sessions
        if s.get("root_session_id") == session_id or s.get("session_id") == session_id
    ]
    return tree


class BranchRequest(BaseModel):
    parent_session_id: str
    message_index: int


@router.post("/{session_id}/branch")
def branch_session(session_id: str, req: BranchRequest) -> JSONResponse:
    """从指定消息点分支出新会话。"""
    sessions = _runtime.get("sessions")
    if not sessions:
        return JSONResponse(status_code=500, content={"detail": "服务未初始化"})
    parent = sessions.load(session_id)
    if parent is None:
        return JSONResponse(status_code=404, content={"detail": "源会话不存在"})

    # 创建分支会话，继承到 message_index 为止的历史
    import uuid
    new_id = str(uuid.uuid4())[:8]
    new_session = sessions.get_or_create(new_id, parent_session_id=session_id)
    new_session.messages = parent.messages[:req.message_index]
    new_session.root_session_id = parent.root_session_id or session_id
    sessions.save(new_session)

    return JSONResponse(content={
        "session_id": new_id,
        "parent_session_id": session_id,
        "root_session_id": new_session.root_session_id,
        "message_count": len(new_session.messages),
    })


@router.delete("/{session_id}")
def delete_session(session_id: str) -> JSONResponse:
    """删除指定会话。"""
    sessions = _runtime.get("sessions")
    if not sessions:
        return JSONResponse(status_code=500, content={"detail": "服务未初始化"})
    path = sessions._path(session_id)
    if path.exists():
        path.unlink()
        if session_id in sessions._cache:
            del sessions._cache[session_id]
        return JSONResponse(content={"deleted": True})
    return JSONResponse(status_code=404, content={"detail": "会话不存在"})