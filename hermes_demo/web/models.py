from __future__ import annotations

from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    parent_session_id: str | None = None


class TravelPlanCreate(BaseModel):
    title: str
    destination: str
    start_date: str
    end_date: str
    origin_city: str
    notes_source: str
