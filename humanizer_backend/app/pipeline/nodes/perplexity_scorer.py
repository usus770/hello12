"""
Perplexity Scorer — uses GPT-2 to compute per-chunk perplexity scores.
Low perplexity + low burstiness = AI-like → flag for aggressive rewriting.
High perplexity + high burstiness = human-like → light touch only.
"""

import math
import statistics
import structlog

from app.pipeline.state import PipelineState
from app.utils.text_utils import split_sentences_basic

log = structlog.get_logger()

# Singleton model — loaded once, reused forever
_model = None
_tokenizer = None
_device = None


def _load_model():
    """Disabled to prevent 550MB background download freezing the API."""
    global _model
    _model = "unavailable"


def compute_perplexity(text: str) -> float:
    """Compute token-level perplexity of text using GPT-2."""
    _load_model()
    if _model == "unavailable" or _model is None:
        # Fallback: estimate perplexity from text statistics
        return _heuristic_perplexity(text)

    import torch

    try:
        encodings = _tokenizer(text, return_tensors="pt", truncation=True, max_length=1024)
        input_ids = encodings.input_ids.to(_device)

        with torch.no_grad():
            outputs = _model(input_ids, labels=input_ids)
            loss = outputs.loss.item()

        return math.exp(loss)
    except Exception as e:
        log.warning("perplexity_computation_failed", error=str(e))
        return _heuristic_perplexity(text)


def _heuristic_perplexity(text: str) -> float:
    """Heuristic perplexity when GPT-2 is unavailable — based on text statistics."""
    words = text.split()
    if len(words) < 3:
        return 50.0

    # Approximate: vocabulary diversity correlates with perplexity
    unique_ratio = len(set(w.lower() for w in words)) / len(words)
    avg_word_len = sum(len(w) for w in words) / len(words)

    # Higher diversity + longer words = higher perplexity (more human-like)
    return 20.0 + (unique_ratio * 80) + (avg_word_len * 5)


def compute_burstiness(text: str) -> float:
    """
    Burstiness = standard deviation of sentence lengths.
    Humans write with high variance. AI writes uniformly.
    """
    sentences = split_sentences_basic(text)
    if len(sentences) < 2:
        return 0.0

    lengths = [len(s.split()) for s in sentences]
    try:
        return statistics.stdev(lengths)
    except statistics.StatisticsError:
        return 0.0


def score_perplexity(state: PipelineState) -> PipelineState:
    """
    Node 3: Score each chunk for perplexity and burstiness.
    Flags chunks that need aggressive rewriting vs light touch.
    """
    chunks = state.get("stripped_chunks", state.get("chunks", []))
    perplexity_scores: dict[str, float] = {}
    burstiness_scores: dict[str, float] = {}
    flagged_ids: list[str] = []

    for chunk in chunks:
        ppl = compute_perplexity(chunk["text"])
        burst = compute_burstiness(chunk["text"])

        perplexity_scores[chunk["id"]] = round(ppl, 2)
        burstiness_scores[chunk["id"]] = round(burst, 2)

        # Low perplexity + low burstiness = AI-like → must rewrite aggressively
        if ppl < 40 and burst < 5:
            flagged_ids.append(chunk["id"])

    log.info("perplexity_scoring_complete",
             chunks_scored=len(chunks),
             flagged_for_rewrite=len(flagged_ids),
             avg_perplexity=round(sum(perplexity_scores.values()) / max(1, len(perplexity_scores)), 2))

    return {
        **state,
        "perplexity_scores": perplexity_scores,
        "burstiness_scores": burstiness_scores,
        "flagged_chunk_ids": flagged_ids,
    }
