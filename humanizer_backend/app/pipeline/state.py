"""LangGraph pipeline state schema — the data structure flowing through all nodes."""

from typing import TypedDict, Literal


class Chunk(TypedDict):
    id: str
    text: str
    chunk_type: str  # factual|transitional|conclusory|argumentative|descriptive
    sentence_indices: list[int]
    original_text: str  # preserved for diff


class ChangeRecord(TypedDict):
    rule_name: str
    original_span: str
    replacement: str
    chunk_id: str


class PipelineState(TypedDict, total=False):
    original_text: str
    chunks: list[Chunk]
    stripped_chunks: list[Chunk]
    perplexity_scores: dict[str, float]
    burstiness_scores: dict[str, float]
    rewritten_chunks: list[Chunk]
    style_applied_chunks: list[Chunk]
    noise_applied_chunks: list[Chunk]
    final_text: str
    semantic_similarity: float
    detector_score_before: float
    detector_score_after: float
    flagged_chunk_ids: list[str]
    iteration: int
    max_iterations: int
    changes_log: list[ChangeRecord]
    tone: Literal["academic", "casual", "blog", "technical", "formal"]
    target_score: float
    error: str | None
    llm_provider_used: str
    warnings: list[str]
