"""
LLM Rewriter — Multi-LLM orchestration with consensus scoring.
Primary: Groq (FREE, ultra-fast). Also supports Ollama, OpenAI, Anthropic.
Picks winner by perplexity + burstiness score.
"""

import asyncio
import structlog
import httpx

from app.pipeline.state import PipelineState, Chunk
from app.pipeline.nodes.perplexity_scorer import compute_perplexity, compute_burstiness
from app.config import settings

log = structlog.get_logger()

# System prompt — used verbatim for all LLM calls
REWRITE_SYSTEM_PROMPT = """You are a writing editor. Your only job is to rewrite the given paragraph
so it sounds like a specific thoughtful human wrote it — not an AI.

STRICT RULES:
- Vary sentence length: deliberately mix short sentences (under 10 words)
  with longer ones (20-35 words). Never have 3+ consecutive sentences
  of similar length.
- Add one mild opinion, reaction, or acknowledgment of complexity per
  paragraph. Examples: "though this depends on context", "which is fair",
  "not always the case", "worth being honest about".
- Use first person ("I", "we") when the original text's context allows it.
- Use contractions in casual/blog modes. Avoid in academic/formal modes.
- Never use: delve, tapestry, testament, pivotal, groundbreaking, nestled,
  vibrant, robust (non-technical), leverage (non-technical), foster,
  embark, showcase, underscore, highlight (as a verb at end of sentence),
  moreover, furthermore, in conclusion, it is worth noting.
- Never use em dashes. Use colons or break into two sentences instead.
- Do not add bullet points or any markdown formatting.
- Preserve ALL factual claims, numbers, names, and dates exactly.
- Do not add information that was not in the original.
- Target tone: {tone}
- Flagged issues in this chunk: {flagged_patterns}
OUTPUT: Only the rewritten paragraph. No preamble, no explanation."""


async def _call_groq(text: str, tone: str, flagged: str) -> str | None:
    """Call Groq API (FREE tier, ultra-fast inference). OpenAI-compatible API."""
    if not settings.GROQ_API_KEY:
        return None
    prompt = REWRITE_SYSTEM_PROMPT.format(tone=tone, flagged_patterns=flagged)
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": text},
                    ],
                    "temperature": 0.75,
                    "max_tokens": 2048,
                    "top_p": 0.9,
                },
            )
            if response.status_code == 200:
                data = response.json()
                result = data["choices"][0]["message"]["content"].strip()
                log.info("groq_call_success", model=settings.GROQ_MODEL, chars=len(result))
                return result
            else:
                log.warning("groq_error", status=response.status_code, body=response.text[:200])
                return None
    except Exception as e:
        log.warning("groq_unavailable", error=str(e))
        return None


async def _call_ollama(text: str, tone: str, flagged: str) -> str | None:
    """Call local Ollama model."""
    prompt = REWRITE_SYSTEM_PROMPT.format(tone=tone, flagged_patterns=flagged)
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "prompt": f"{prompt}\n\nText to rewrite:\n{text}",
                    "stream": False,
                    "options": {"temperature": 0.7, "top_p": 0.9}
                },
            )
            if response.status_code == 200:
                data = response.json()
                return data.get("response", "").strip()
            else:
                log.warning("ollama_error", status=response.status_code)
                return None
    except Exception as e:
        log.warning("ollama_unavailable", error=str(e))
        return None


async def _call_openai(text: str, tone: str, flagged: str) -> str | None:
    """Call OpenAI GPT-4o (optional, if API key present)."""
    if not settings.OPENAI_API_KEY:
        return None
    prompt = REWRITE_SYSTEM_PROMPT.format(tone=tone, flagged_patterns=flagged)
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": "gpt-4o",
                    "messages": [
                        {"role": "system", "content": prompt},
                        {"role": "user", "content": text},
                    ],
                    "temperature": 0.7,
                },
            )
            if response.status_code == 200:
                return response.json()["choices"][0]["message"]["content"].strip()
            return None
    except Exception as e:
        log.warning("openai_unavailable", error=str(e))
        return None


async def _call_anthropic(text: str, tone: str, flagged: str) -> str | None:
    """Call Anthropic Claude (optional, if API key present)."""
    if not settings.ANTHROPIC_API_KEY:
        return None
    prompt = REWRITE_SYSTEM_PROMPT.format(tone=tone, flagged_patterns=flagged)
    try:
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 2048,
                    "system": prompt,
                    "messages": [{"role": "user", "content": text}],
                },
            )
            if response.status_code == 200:
                return response.json()["content"][0]["text"].strip()
            return None
    except Exception as e:
        log.warning("anthropic_unavailable", error=str(e))
        return None


def _score_output(text: str) -> float:
    """Score an LLM output: higher perplexity + burstiness = more human-like = better."""
    ppl = compute_perplexity(text)
    burst = compute_burstiness(text)
    return ppl * 0.6 + burst * 10  # Weighted combination


async def _rewrite_chunk_with_retry(chunk: Chunk, tone: str, max_retries: int = 3) -> tuple[str, str]:
    """
    Rewrite a single chunk using multi-LLM with consensus.
    Returns (rewritten_text, provider_name).
    Priority: Groq (free+fast) > Ollama > OpenAI > Anthropic
    """
    flagged = f"chunk_type={chunk['chunk_type']}"

    for attempt in range(max_retries):
        try:
            # Launch all available LLMs concurrently
            results = await asyncio.gather(
                _call_groq(chunk["text"], tone, flagged),
                _call_ollama(chunk["text"], tone, flagged),
                _call_openai(chunk["text"], tone, flagged),
                _call_anthropic(chunk["text"], tone, flagged),
                return_exceptions=True,
            )

            candidates: list[tuple[str, str, float]] = []

            providers = ["groq", "ollama", "openai", "anthropic"]
            for text, provider in zip(results, providers):
                if isinstance(text, str) and text and len(text) > 10:
                    score = _score_output(text)
                    candidates.append((text, provider, score))

            if candidates:
                # Pick winner: highest score (most human-like)
                candidates.sort(key=lambda x: x[2], reverse=True)
                winner_text, winner_provider, winner_score = candidates[0]
                log.info("llm_rewrite_winner",
                         provider=winner_provider,
                         score=round(winner_score, 2),
                         candidates=len(candidates),
                         attempt=attempt + 1)
                return winner_text, winner_provider

        except Exception as e:
            log.warning("rewrite_attempt_failed", attempt=attempt + 1, error=str(e))
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff

    # All attempts failed — return original (pattern-stripped) text
    log.warning("all_llm_attempts_failed", chunk_id=chunk["id"])
    return chunk["text"], "fallback"


async def rewrite_llm(state: PipelineState) -> PipelineState:
    """
    Node 4: Multi-LLM rewriting with consensus scoring.
    Only rewrites flagged chunks. Passes through unflagged chunks unchanged.
    """
    chunks = state.get("stripped_chunks", state.get("chunks", []))
    flagged_ids = state.get("flagged_chunk_ids", [])
    tone = state.get("tone", "casual")
    changes_log = state.get("changes_log", [])
    rewritten: list[Chunk] = []
    provider_used = "none"

    # If no chunks flagged, flag all (first iteration)
    if not flagged_ids:
        flagged_ids = [c["id"] for c in chunks]

    for chunk in chunks:
        if chunk["id"] in flagged_ids:
            new_text, provider = await _rewrite_chunk_with_retry(chunk, tone)
            provider_used = provider
            changes_log.append({
                "rule_name": f"llm_rewrite_{provider}",
                "original_span": chunk["text"][:80] + "...",
                "replacement": new_text[:80] + "...",
                "chunk_id": chunk["id"],
            })
            rewritten.append({**chunk, "text": new_text})
        else:
            rewritten.append(chunk)

    log.info("llm_rewriting_complete",
             rewritten=len([c for c in chunks if c["id"] in flagged_ids]),
             passed_through=len(chunks) - len(flagged_ids),
             provider=provider_used)

    return {**state, "rewritten_chunks": rewritten, "changes_log": changes_log, "llm_provider_used": provider_used}
