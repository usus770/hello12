"""
AI Detector — FREE perplexity-based AI detection.
No paid API needed. Uses GPT-2 perplexity + burstiness + vocabulary analysis.
Also supports optional paid APIs (GPTZero, Sapling) if keys are provided.
"""

import asyncio
import re
import structlog
import httpx

from app.pipeline.state import PipelineState
from app.pipeline.nodes.perplexity_scorer import compute_perplexity, compute_burstiness
from app.utils.text_utils import split_sentences_basic
from app.config import settings

log = structlog.get_logger()


def _local_ai_detection(text: str) -> tuple[float, list[dict]]:
    """
    FREE local AI detection using perplexity + burstiness + vocabulary analysis.
    Returns (ai_score 0-1, flagged_sentences).
    """
    sentences = split_sentences_basic(text)
    if not sentences:
        return 0.5, []

    # Per-sentence scoring
    sentence_scores = []
    for i, sent in enumerate(sentences):
        ppl = compute_perplexity(sent)
        words = sent.split()
        word_len = len(words)

        # Factors that indicate AI writing:
        ai_signals = 0.0
        total_signals = 0.0

        # 1. Low perplexity = predictable = AI-like
        total_signals += 1
        if ppl < 30:
            ai_signals += 1.0
        elif ppl < 50:
            ai_signals += 0.6
        elif ppl < 80:
            ai_signals += 0.3

        # 2. Sentence length uniformity (AI tends to write 15-22 word sentences)
        total_signals += 1
        if 14 <= word_len <= 22:
            ai_signals += 0.7
        elif 10 <= word_len <= 30:
            ai_signals += 0.3

        # 3. AI vocabulary detection
        ai_words = [
            "moreover", "furthermore", "delve", "pivotal", "testament",
            "groundbreaking", "unprecedented", "facilitate", "utilize",
            "leverage", "foster", "robust", "comprehensive", "paradigm",
            "holistic", "multifaceted", "intricate", "meticulous",
            "navigate", "underscore", "showcase", "embark", "tapestry",
        ]
        total_signals += 1
        lower_sent = sent.lower()
        ai_word_count = sum(1 for w in ai_words if w in lower_sent)
        if ai_word_count >= 2:
            ai_signals += 1.0
        elif ai_word_count == 1:
            ai_signals += 0.5

        # 4. Starts with transitional phrase (AI loves these)
        total_signals += 1
        ai_starts = [
            "moreover", "furthermore", "additionally", "however",
            "nevertheless", "in conclusion", "it is worth noting",
            "it is important", "consequently", "subsequently",
        ]
        if any(lower_sent.startswith(s) for s in ai_starts):
            ai_signals += 0.8

        # 5. Contains listing patterns ("firstly... secondly... thirdly")
        total_signals += 1
        if re.search(r'\b(firstly|secondly|thirdly|finally)\b', lower_sent, re.IGNORECASE):
            ai_signals += 0.6

        score = ai_signals / total_signals if total_signals > 0 else 0.5
        sentence_scores.append({
            "text": sent,
            "score": round(score, 3),
            "index": i,
        })

    # Overall burstiness check
    burstiness = compute_burstiness(text)

    # Aggregate score
    avg_sent_score = sum(s["score"] for s in sentence_scores) / len(sentence_scores)

    # Low burstiness penalty (AI writes with uniform sentence lengths)
    burstiness_penalty = 0.0
    if burstiness < 3:
        burstiness_penalty = 0.15
    elif burstiness < 6:
        burstiness_penalty = 0.08

    aggregate = min(1.0, avg_sent_score + burstiness_penalty)

    # Flag sentences with high AI likelihood
    flagged = [s for s in sentence_scores if s["score"] > 0.5]

    return round(aggregate, 3), flagged


async def _call_gptzero(text: str) -> float | None:
    """Optional: call GPTZero API if key is present."""
    if not settings.GPTZERO_API_KEY:
        return None
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://api.gptzero.me/v2/predict/text",
                headers={"x-api-key": settings.GPTZERO_API_KEY},
                json={"document": text},
            )
            if resp.status_code == 200:
                data = resp.json()
                return data.get("documents", [{}])[0].get("completely_generated_prob", None)
    except Exception as e:
        log.warning("gptzero_call_failed", error=str(e))
    return None


async def _call_sapling(text: str) -> float | None:
    """Optional: call Sapling API if key is present."""
    if not settings.SAPLING_API_KEY:
        return None
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://api.sapling.ai/api/v1/aidetect",
                json={"key": settings.SAPLING_API_KEY, "text": text},
            )
            if resp.status_code == 200:
                return resp.json().get("score", None)
    except Exception as e:
        log.warning("sapling_call_failed", error=str(e))
    return None


async def detect_score(state: PipelineState) -> PipelineState:
    """
    Node 8: Score the final text for AI detection probability.
    Uses local perplexity-based detection (always free).
    Optionally augments with paid API detectors if keys are present.
    """
    final_text = state.get("final_text", "")
    if not final_text:
        final_text = "\n\n".join(c["text"] for c in
                    state.get("noise_applied_chunks",
                    state.get("style_applied_chunks",
                    state.get("rewritten_chunks", []))))

    # Always run local detection (free)
    local_score, flagged_sentences = _local_ai_detection(final_text)

    # Also detect original for comparison
    original_score, _ = _local_ai_detection(state.get("original_text", ""))

    # Optionally call paid APIs
    gptzero_score = await _call_gptzero(final_text)
    sapling_score = await _call_sapling(final_text)

    # Build detector breakdown
    per_detector: dict[str, float] = {"local_perplexity": local_score}
    scores = [local_score]
    weights = [1.0]

    if gptzero_score is not None:
        per_detector["gptzero"] = gptzero_score
        scores.append(gptzero_score)
        weights.append(1.5)  # Higher weight for real API

    if sapling_score is not None:
        per_detector["sapling"] = sapling_score
        scores.append(sapling_score)
        weights.append(1.5)

    # Weighted average
    weighted_sum = sum(s * w for s, w in zip(scores, weights))
    total_weight = sum(weights)
    aggregate = round(weighted_sum / total_weight, 3)

    # Flagged chunk IDs for potential re-rewrite
    flagged_chunk_ids = []
    chunks = state.get("noise_applied_chunks", state.get("rewritten_chunks", []))
    for chunk in chunks:
        chunk_score, _ = _local_ai_detection(chunk["text"])
        if chunk_score > state.get("target_score", 0.3):
            flagged_chunk_ids.append(chunk["id"])

    log.info("detection_complete",
             original_score=original_score,
             final_score=aggregate,
             detectors_used=len(per_detector),
             flagged_chunks=len(flagged_chunk_ids))

    return {
        **state,
        "detector_score_before": original_score,
        "detector_score_after": aggregate,
        "flagged_chunk_ids": flagged_chunk_ids,
        "detector_breakdown": per_detector,
    }
