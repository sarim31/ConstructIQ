"""Core domain models for the Drawing Intelligence Engine.

Hierarchy mirrors real construction documents:
    Project  — a job (e.g. "Riverside Medical Center")
    Drawing  — one uploaded PDF drawing set (a file)
    Sheet    — one page of that set, identified by sheet number (A-101, S-201…)

Sheet carries the extracted intelligence: number, title, discipline, revision,
and full text content (which feeds the FTS index and, later, the RAG layer).
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    drawings: Mapped[list["Drawing"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Drawing(Base):
    __tablename__ = "drawings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    filename: Mapped[str] = mapped_column(String(300))
    file_path: Mapped[str] = mapped_column(String(500))
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    project: Mapped["Project"] = relationship(back_populates="drawings")
    sheets: Mapped[list["Sheet"]] = relationship(
        back_populates="drawing", cascade="all, delete-orphan"
    )


class Sheet(Base):
    __tablename__ = "sheets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    drawing_id: Mapped[int] = mapped_column(ForeignKey("drawings.id"), index=True)
    page_number: Mapped[int] = mapped_column(Integer)
    sheet_number: Mapped[str | None] = mapped_column(String(50), index=True)
    title: Mapped[str | None] = mapped_column(String(300))
    discipline: Mapped[str | None] = mapped_column(String(50), index=True)
    revision: Mapped[str | None] = mapped_column(String(20))
    text_content: Mapped[str] = mapped_column(Text, default="")

    drawing: Mapped["Drawing"] = relationship(back_populates="sheets")
