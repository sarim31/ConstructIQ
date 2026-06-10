"""Pydantic schemas — the API contract.

Kept separate from SQLAlchemy models on purpose: what we store and what we
expose can evolve independently (e.g. file_path stays internal).
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class SheetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    drawing_id: int
    page_number: int
    sheet_number: str | None
    title: str | None
    discipline: str | None
    revision: str | None


class DrawingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    filename: str
    page_count: int
    uploaded_at: datetime


class SearchHit(BaseModel):
    sheet: SheetOut
    snippet: str


class AskRequest(BaseModel):
    question: str = Field(min_length=3)


class AskResponse(BaseModel):
    answer: str
    provider: str
    sources: list[SheetOut]
