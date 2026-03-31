"""Detect API route — standalone AI detection endpoint."""

from fastapi import APIRouter
from app.models.schemas.detect import DetectRequest, DetectResponse, FlaggedSentence
from app.pipeline.nodes.detector_client import _local_ai_detection

router = APIRouter(prefix="/api/v1", tags=["detect"])


def _score_to_verdict(score: float) -> tuple[str, float]:
    """Convert AI score to human-readable verdict + confidence."""
    if score < 0.1:
        return "human", 0.95
    elif score < 0.25:
        return "likely_human", 0.8
    elif score < 0.45:
        return "uncertain", 0.5
    elif score < 0.7:
        return "likely_ai", 0.75
    else:
        return "ai", 0.9


@router.post("/detect", response_model=DetectResponse)
async def detect(req: DetectRequest):
    """
    Standalone AI detection — scores text for AI probability.
    Uses FREE local perplexity-based detection.
    """
    score, flagged = _local_ai_detection(req.text)
    verdict, confidence = _score_to_verdict(score)

    return DetectResponse(
        aggregate_score=score,
        verdict=verdict,
        confidence=confidence,
        per_detector={"local_perplexity": score},
        flagged_sentences=[
            FlaggedSentence(text=f["text"], score=f["score"], index=f["index"])
            for f in flagged[:10]  # Limit to top 10
        ],
        cached=False,
    )
