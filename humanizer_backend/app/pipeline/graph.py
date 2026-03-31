"""
LangGraph Pipeline — wires all 8 nodes into a stateful graph with feedback loop.
This is the core intelligence engine that beats every competitor.
"""

import structlog
from langgraph.graph import StateGraph, END

from app.pipeline.state import PipelineState
from app.pipeline.nodes.chunker import chunk_text
from app.pipeline.nodes.pattern_stripper import strip_patterns
from app.pipeline.nodes.perplexity_scorer import score_perplexity
from app.pipeline.nodes.llm_rewriter import rewrite_llm
from app.pipeline.nodes.style_injector import inject_style
from app.pipeline.nodes.noise_injector import inject_noise
from app.pipeline.nodes.semantic_checker import check_semantics
from app.pipeline.nodes.detector_client import detect_score

log = structlog.get_logger()


def _should_loop_back(state: PipelineState) -> str:
    """
    Conditional edge: decide whether to loop back for another rewrite iteration.
    Loop if: score > target AND iteration < max
    """
    score = state.get("detector_score_after", 0)
    target = state.get("target_score", 0.12)
    iteration = state.get("iteration", 0)
    max_iter = state.get("max_iterations", 3)

    if score > target and iteration < max_iter:
        log.info("loop_back_decision",
                 reason="score_above_target",
                 score=score, target=target,
                 iteration=iteration, max_iter=max_iter)
        return "rewrite_again"
    else:
        log.info("pipeline_finishing",
                 score=score, target=target,
                 iteration=iteration)
        return "finish"


def _increment_iteration(state: PipelineState) -> PipelineState:
    """Increment iteration counter before looping back."""
    return {**state, "iteration": state.get("iteration", 0) + 1}


def build_pipeline() -> StateGraph:
    """
    Build the complete LangGraph pipeline.

    Flow:
      chunk_text → strip_patterns → score_perplexity → rewrite_llm →
      inject_style → inject_noise → check_semantics → detect_score →
      [if score > target AND iteration < max] → increment → rewrite_llm (loop)
      [else] → END
    """
    graph = StateGraph(PipelineState)

    # Add all nodes
    graph.add_node("chunk_text", chunk_text)
    graph.add_node("strip_patterns", strip_patterns)
    graph.add_node("score_perplexity", score_perplexity)
    graph.add_node("rewrite_llm", rewrite_llm)
    graph.add_node("inject_style", inject_style)
    graph.add_node("inject_noise", inject_noise)
    graph.add_node("check_semantics", check_semantics)
    graph.add_node("detect_score", detect_score)
    graph.add_node("increment_iteration", _increment_iteration)

    # Linear flow
    graph.set_entry_point("chunk_text")
    graph.add_edge("chunk_text", "strip_patterns")
    graph.add_edge("strip_patterns", "score_perplexity")
    graph.add_edge("score_perplexity", "rewrite_llm")
    graph.add_edge("rewrite_llm", "inject_style")
    graph.add_edge("inject_style", "inject_noise")
    graph.add_edge("inject_noise", "check_semantics")
    graph.add_edge("check_semantics", "detect_score")

    # Conditional: loop back or finish
    graph.add_conditional_edges(
        "detect_score",
        _should_loop_back,
        {
            "rewrite_again": "increment_iteration",
            "finish": END,
        }
    )
    graph.add_edge("increment_iteration", "rewrite_llm")

    return graph.compile()


# Module-level compiled pipeline (singleton)
pipeline = build_pipeline()
