"""Request/Response schemas for detect endpoints."""

from pydantic import BaseModel, Field


class DetectRequest(BaseModel):
    text: str = Field(..., min_length=20, max_length=50000)


class FlaggedSentence(BaseModel):
    text: str
    score: float
    index: int


class DetectResponse(BaseModel):
    aggregate_score: float
    verdict: str  # human|likely_human|uncertain|likely_ai|ai
    confidence: float
    per_detector: dict[str, float]
    flagged_sentences: list[FlaggedSentence] = []
    cached: bool = False
