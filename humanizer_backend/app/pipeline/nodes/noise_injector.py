"""
Noise Injector — structural variation injection to boost burstiness.
Makes text look less uniform (a key AI detection signal).
"""

import re
import random
import structlog

from app.pipeline.state import PipelineState, Chunk

log = structlog.get_logger()


def _move_subordinate_clause(text: str) -> str:
    """Move a trailing subordinate clause to the front (30% chance)."""
    if random.random() > 0.3:
        return text

    # Match: [main clause], [which/that/who + rest]
    pattern = r'^(.+?),\s+(which|that|who)\s+(.+?)([.!?])$'
    match = re.match(pattern, text, re.IGNORECASE)
    if match:
        main = match.group(1)
        connector = match.group(2)
        rest = match.group(3)
        punct = match.group(4)
        # Convert to front-loaded structure
        return f"{rest.capitalize()}, {main[0].lower()}{main[1:]}{punct}"

    return text


def _break_compound_sentences(text: str) -> str:
    """Replace some 'and' conjunctions with period + new sentence (20% of them)."""
    parts = re.split(r',\s+and\s+', text)
    if len(parts) < 2:
        return text

    result = [parts[0]]
    for part in parts[1:]:
        if random.random() < 0.2 and len(part.split()) > 4:
            # Break into new sentence
            result.append(". " + part[0].upper() + part[1:])
        else:
            result.append(", and " + part)

    return "".join(result)


def _casual_transition_swap(text: str) -> str:
    """Replace a formal transition with a casual one (25% chance)."""
    if random.random() > 0.25:
        return text

    swaps = {
        "Also": "On top of that",
        "But": "That said",
        "However": "That said",
        "Because": "Since",
        "So": "Which means",
        "Therefore": "So basically",
    }

    for formal, casual in swaps.items():
        pattern = rf'^{formal},?\s'
        if re.match(pattern, text, re.IGNORECASE):
            text = re.sub(pattern, f"{casual}, ", text, count=1, flags=re.IGNORECASE)
            break

    return text


def _insert_short_sentence(text: str) -> str:
    """After very long sentences (30+ words), inject a terse summary."""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    if len(sentences) < 2:
        return text

    result = []
    short_injections = [
        "That matters.", "Simple as that.", "The point stands.",
        "Fair enough.", "Hard to argue with that.", "Makes sense.",
        "Worth noting.", "Key point here.", "Not surprising.",
    ]

    for s in sentences:
        result.append(s)
        if len(s.split()) > 28 and random.random() < 0.4:
            result.append(random.choice(short_injections))

    return " ".join(result)


def inject_noise(state: PipelineState) -> PipelineState:
    """
    Node 6: Apply structural variations for burstiness boosting.
    Skips TECHNICAL tone mode (requires clinical precision).
    """
    chunks = state.get("style_applied_chunks", state.get("rewritten_chunks", []))
    tone = state.get("tone", "casual")

    # Technical mode: no noise injection
    if tone == "technical":
        log.info("noise_injection_skipped", reason="technical_mode")
        return {**state, "noise_applied_chunks": chunks}

    noised: list[Chunk] = []
    for chunk in chunks:
        text = chunk["text"]
        text = _move_subordinate_clause(text)
        text = _break_compound_sentences(text)
        text = _casual_transition_swap(text)
        text = _insert_short_sentence(text)
        noised.append({**chunk, "text": text})

    log.info("noise_injection_complete", chunks=len(noised))
    return {**state, "noise_applied_chunks": noised}
