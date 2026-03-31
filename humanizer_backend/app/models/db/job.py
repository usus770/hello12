"""HumanizeJob ORM model — tracks every humanization request."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Integer, Float, Text, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class HumanizeJob(Base):
    __tablename__ = "humanize_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)  # queued|processing|done|failed
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    result_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    tone: Mapped[str] = mapped_column(String(20), default="casual")
    word_count_in: Mapped[int] = mapped_column(Integer, default=0)
    word_count_out: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_score_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_score_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    semantic_similarity: Mapped[float | None] = mapped_column(Float, nullable=True)
    iterations_run: Mapped[int] = mapped_column(Integer, default=0)
    changes_log: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    detector_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    warnings: Mapped[list | None] = mapped_column(JSON, nullable=True)
    processing_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
