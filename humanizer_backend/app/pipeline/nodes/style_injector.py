"""
Style Injector — per-tone post-rewrite transformations.
Enforces tone-specific writing conventions after LLM rewriting.
"""

import re
import random
import structlog

from app.pipeline.state import PipelineState, Chunk

log = structlog.get_logger()

# Contraction mappings
CONTRACTIONS = {
    r'\bdo not\b': "don't", r'\bdoes not\b': "doesn't", r'\bdid not\b': "didn't",
    r'\bwill not\b': "won't", r'\bwould not\b': "wouldn't", r'\bcould not\b': "couldn't",
    r'\bshould not\b': "shouldn't", r'\bcannot\b': "can't", r'\bcan not\b': "can't",
    r'\bit is\b': "it's", r'\bthat is\b': "that's", r'\bwhat is\b': "what's",
    r'\bthere is\b': "there's", r'\bhere is\b': "here's",
    r'\bI am\b': "I'm", r'\bI have\b': "I've", r'\bI will\b': "I'll",
    r'\bwe are\b': "we're", r'\bwe have\b': "we've", r'\bthey are\b': "they're",
    r'\byou are\b': "you're", r'\byou have\b': "you've",
    r'\bhe is\b': "he's", r'\bshe is\b': "she's", r'\bis not\b': "isn't",
    r'\bare not\b': "aren't", r'\bwas not\b': "wasn't", r'\bwere not\b': "weren't",
    r'\bhas not\b': "hasn't", r'\bhave not\b': "haven't", r'\bhad not\b': "hadn't",
}

CASUAL_ASIDES = [
    "honestly", "to be fair", "if we're being real",
    "that said", "mind you", "interestingly enough",
]

ACADEMIC_REPLACEMENTS = {
    r'\bI think\b': ["This suggests", "The evidence indicates", "It appears"],
    r'\bI believe\b': ["The data suggests", "This points to", "Analysis indicates"],
}


def _apply_academic(text: str) -> str:
    """Academic: no contractions, formal hedging, no first person opinions."""
    # Reverse contractions
    for contraction, expansion in {
        "don't": "do not", "doesn't": "does not", "didn't": "did not",
        "won't": "will not", "wouldn't": "would not", "can't": "cannot",
        "shouldn't": "should not", "couldn't": "could not",
        "it's": "it is", "that's": "that is", "there's": "there is",
        "I'm": "I am", "I've": "I have", "we're": "we are",
        "they're": "they are", "you're": "you are", "isn't": "is not",
        "aren't": "are not", "wasn't": "was not", "weren't": "were not",
    }.items():
        text = re.sub(re.escape(contraction), expansion, text, flags=re.IGNORECASE)

    # Replace first-person opinions
    for pattern, replacements in ACADEMIC_REPLACEMENTS.items():
        text = re.sub(pattern, random.choice(replacements), text, flags=re.IGNORECASE)

    return text


def _apply_casual(text: str) -> str:
    """Casual: force contractions, allow informal starts, add asides."""
    # Force contractions
    for pattern, contraction in CONTRACTIONS.items():
        text = re.sub(pattern, contraction, text, flags=re.IGNORECASE)

    # Maybe add a conversational aside (30% chance per chunk)
    if random.random() < 0.3:
        sentences = text.split(". ")
        if len(sentences) > 2:
            insert_at = random.randint(1, len(sentences) - 1)
            aside = random.choice(CASUAL_ASIDES)
            sentences[insert_at] = f"{aside.capitalize()}, {sentences[insert_at][0].lower()}{sentences[insert_at][1:]}"
            text = ". ".join(sentences)

    return text


def _apply_blog(text: str) -> str:
    """Blog: punchy sentences, rhetorical questions, casual but structured."""
    # Force contractions (blogs use them)
    for pattern, contraction in CONTRACTIONS.items():
        text = re.sub(pattern, contraction, text, flags=re.IGNORECASE)

    # Extract a key sentence and make it standalone (punchy paragraph)
    sentences = text.split(". ")
    if len(sentences) > 3:
        # Find the shortest impactful sentence
        short_sentences = [(i, s) for i, s in enumerate(sentences) if 5 < len(s.split()) < 12]
        if short_sentences:
            idx, sentence = random.choice(short_sentences)
            sentences.pop(idx)
            sentences.insert(0, sentence)

    return ". ".join(sentences)


def _apply_technical(text: str) -> str:
    """Technical: remove opinions, ensure specificity, clinical tone."""
    # Remove opinion markers
    opinion_patterns = [
        r'\bhonestly,?\s*', r'\bto be fair,?\s*', r'\binterestingly,?\s*',
        r'\bsurprisingly,?\s*', r'\bI think\s*', r'\bI believe\s*',
        r'\bin my (opinion|view),?\s*',
    ]
    for pattern in opinion_patterns:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # Replace vague quantities
    vague_replacements = {
        r'\bmany\b': "several", r'\bsome\b': "certain", r'\boften\b': "frequently",
        r'\ba lot of\b': "numerous", r'\bquite a few\b': "multiple",
    }
    for pattern, replacement in vague_replacements.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    return text


def _apply_formal(text: str) -> str:
    """Formal: no contractions, no first person, full clause structures."""
    # Reverse all contractions
    text = _apply_academic(text)

    # Remove first person
    text = re.sub(r'\bI\b', "one", text)
    text = re.sub(r'\bwe\b', "it is understood that", text, flags=re.IGNORECASE)
    text = re.sub(r'\bmy\b', "the", text, flags=re.IGNORECASE)
    text = re.sub(r'\bour\b', "the", text, flags=re.IGNORECASE)

    # Remove informal transitions
    informal = [r'\bBut\b', r'\bAnd\b', r'\bSo\b']
    replacements = ["However,", "Additionally,", "Therefore,"]
    for pattern, replacement in zip(informal, replacements):
        text = re.sub(f'^{pattern}', replacement, text, flags=re.MULTILINE)

    return text


STYLE_FUNCTIONS = {
    "academic": _apply_academic,
    "casual": _apply_casual,
    "blog": _apply_blog,
    "technical": _apply_technical,
    "formal": _apply_formal,
}


def inject_style(state: PipelineState) -> PipelineState:
    """
    Node 5: Apply tone-specific style transformations.
    """
    chunks = state.get("rewritten_chunks", state.get("stripped_chunks", []))
    tone = state.get("tone", "casual")
    style_fn = STYLE_FUNCTIONS.get(tone, _apply_casual)

    styled: list[Chunk] = []
    for chunk in chunks:
        styled_text = style_fn(chunk["text"])
        styled.append({**chunk, "text": styled_text})

    log.info("style_injection_complete", tone=tone, chunks=len(styled))
    return {**state, "style_applied_chunks": styled}
