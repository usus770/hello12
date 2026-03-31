"""Text utilities — sentence splitting, word counting, helpers."""

import re
import hashlib


def word_count(text: str) -> int:
    return len(text.split())


def char_count(text: str) -> int:
    return len(text)


def chunk_id(text: str) -> str:
    """Generate stable chunk ID from content hash."""
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def split_sentences_basic(text: str) -> list[str]:
    """Basic sentence splitter as fallback when spaCy is unavailable."""
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)
    return [s.strip() for s in sentences if s.strip()]


def preserve_paragraph_breaks(text: str) -> list[str]:
    """Split text into paragraphs while preserving structure."""
    paragraphs = re.split(r'\n\s*\n', text)
    return [p.strip() for p in paragraphs if p.strip()]
