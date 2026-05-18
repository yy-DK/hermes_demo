"""Travel API，旅行计划管理接口。"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from hermes_demo.web.runtime import _runtime

router = APIRouter(prefix="/api/travel", tags=["travel"])

# 旅行计划存储路径
def _travel_dir() -> Path:
    config = _runtime.get("config")
    if config:
        return config.workspace_path / "data" / "travel"
    return Path("data") / "travel"


class CreatePlanRequest(BaseModel):
    destination: str
    start_date: str = ""
    end_date: str = ""
    preferences: str = ""
    budget: str = ""


class UpdateCandidateRequest(BaseModel):
    candidate_id: str
    action: str  # accept / reject
    notes: str = ""


class GenerateItineraryRequest(BaseModel):
    plan_id: str


# ── 计划 CRUD ──────────────────────────────────────────

@router.get("/plans")
def list_plans() -> list[dict]:
    """列出所有旅行计划。"""
    travel_dir = _travel_dir()
    if not travel_dir.exists():
        return []
    plans = []
    for f in travel_dir.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            plans.append(data)
        except Exception:
            continue
    plans.sort(key=lambda p: p.get("updated_at", ""), reverse=True)
    return plans


@router.post("/plans")
def create_plan(req: CreatePlanRequest) -> JSONResponse:
    """创建旅行计划。"""
    plan_id = uuid.uuid4().hex[:8]
    now = datetime.now().isoformat()
    plan = {
        "plan_id": plan_id,
        "destination": req.destination,
        "start_date": req.start_date,
        "end_date": req.end_date,
        "preferences": req.preferences,
        "budget": req.budget,
        "candidates": [],
        "itinerary": None,
        "status": "draft",
        "created_at": now,
        "updated_at": now,
    }
    travel_dir = _travel_dir()
    travel_dir.mkdir(parents=True, exist_ok=True)
    (travel_dir / f"{plan_id}.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return JSONResponse(content=plan)


@router.get("/plans/{plan_id}")
def get_plan(plan_id: str) -> JSONResponse:
    """获取单个旅行计划详情。"""
    travel_dir = _travel_dir()
    path = travel_dir / f"{plan_id}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "计划不存在"})
    data = json.loads(path.read_text(encoding="utf-8"))
    return JSONResponse(content=data)


@router.delete("/plans/{plan_id}")
def delete_plan(plan_id: str) -> JSONResponse:
    """删除旅行计划。"""
    travel_dir = _travel_dir()
    path = travel_dir / f"{plan_id}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "计划不存在"})
    path.unlink()
    return JSONResponse(content={"deleted": True})


# ── 候选地点 ────────────────────────────────────────────

@router.post("/plans/{plan_id}/candidates")
def add_candidate(plan_id: str, candidate: dict) -> JSONResponse:
    """添加候选地点。"""
    travel_dir = _travel_dir()
    path = travel_dir / f"{plan_id}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "计划不存在"})
    plan = json.loads(path.read_text(encoding="utf-8"))

    candidate["id"] = uuid.uuid4().hex[:6]
    candidate["status"] = "pending"
    plan.setdefault("candidates", []).append(candidate)
    plan["updated_at"] = datetime.now().isoformat()
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    return JSONResponse(content=candidate)


@router.patch("/plans/{plan_id}/candidates/{candidate_id}")
def update_candidate(plan_id: str, candidate_id: str, req: UpdateCandidateRequest) -> JSONResponse:
    """更新候选地点状态（接受/拒绝）。"""
    travel_dir = _travel_dir()
    path = travel_dir / f"{plan_id}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "计划不存在"})
    plan = json.loads(path.read_text(encoding="utf-8"))

    for c in plan.get("candidates", []):
        if c.get("id") == candidate_id:
            c["status"] = "accepted" if req.action == "accept" else "rejected"
            if req.notes:
                c["notes"] = req.notes
            break

    plan["updated_at"] = datetime.now().isoformat()
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    return JSONResponse(content={"updated": True})


# ── 行程生成 ────────────────────────────────────────────

@router.post("/generate-itinerary")
async def generate_itinerary(req: GenerateItineraryRequest) -> JSONResponse:
    """调用模型生成旅行行程。"""
    travel_dir = _travel_dir()
    path = travel_dir / f"{req.plan_id}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"detail": "计划不存在"})
    plan = json.loads(path.read_text(encoding="utf-8"))

    # 构建行程生成提示
    accepted = [c for c in plan.get("candidates", []) if c.get("status") == "accepted"]
    prompt_parts = [
        f"目的地: {plan['destination']}",
        f"日期: {plan.get('start_date', '未定')} ~ {plan.get('end_date', '未定')}",
        f"偏好: {plan.get('preferences', '无')}",
        f"预算: {plan.get('budget', '无')}",
    ]
    if accepted:
        places = ", ".join(c.get("name", str(c)) for c in accepted)
        prompt_parts.append(f"已选地点: {places}")

    prompt = "请根据以下信息生成详细的旅行行程安排，按天列出活动和建议：\n" + "\n".join(prompt_parts)

    from hermes_demo.providers.litellm_provider import LiteLLMProvider
    from hermes_demo.config.loader import load_config

    config = load_config()
    provider = LiteLLMProvider(
        model=config.model.name,
        api_key=config.model.api_key,
        api_base=config.model.api_base,
        temperature=0.7,
        max_tokens=4096,
    )

    messages = [
        {"role": "system", "content": "你是一位专业旅行规划师，擅长根据偏好和预算制定详细行程。"},
        {"role": "user", "content": prompt},
    ]

    try:
        response = await provider.chat_with_retry(messages)
        itinerary_text = response.get("content", "")
        plan["itinerary"] = itinerary_text
        plan["status"] = "generated"
        plan["updated_at"] = datetime.now().isoformat()
        path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        return JSONResponse(content={"itinerary": itinerary_text})
    except Exception as e:
        return JSONResponse(status_code=500, content={"detail": f"行程生成失败: {e}"})