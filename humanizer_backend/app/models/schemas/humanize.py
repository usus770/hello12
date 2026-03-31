"""Request/Response schemas for humanize endpoints."""

from typing import Literal
from pydantic import BaseModel, Field


class HumanizeOptions(BaseModel):
    aggressive_mode: bool = False
    preserve_structure: bool = True


class HumanizeRequest(BaseModel):
    text: str = Field(..., min_length=20, max_length=50000)
    tone: Literal["academic", "casual", "blog", "technical", "formal"] = "casual"
    target_detector_score: float = Field(default=0.12, ge=0.05, le=0.40)
    options: HumanizeOptions = HumanizeOptions()


class ChangesSummary(BaseModel):
    rules_applied: int = 0
    llm_rewrites: int = 0
    llm_provider: str = "none"


class WordCount(BaseModel):
    input: int
    output: int


class HumanizeResponse(BaseModel):
    job_id: str
    status: str
    original_text: str | None = None
    result_text: str | None = None
    ai_score_before: float | None = None
    ai_score_after: float | None = None
    semantic_similarity: float | None = None
    iterations_run: int = 0
    word_count: WordCount | None = None
    changes_summary: ChangesSummary | None = None
    detector_breakdown: dict | None = None
    warnings: list[str] = []
    processing_ms: int | None = None
    poll_url: str | None = None


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    result_text: str | None = None
    ai_score_after: float | None = None
    processing_ms: int | None = None
    error_message: str | None = None
