"""
Semantic Checker — validates meaning preservation after rewriting.
Uses sentence-transformers for cosine similarity + spaCy NER for entity checking.
"""

import structlog
from app.pipeline.state import PipelineState
from app.config import settings

log = structlog.get_logger()

# Singleton model
_st_model = None


def _load_st_model():
    global _st_model
    _st_model = "unavailable"
    return "unavailable"
        log.warning("sentence_transformer_unavailable", error=str(e))
        _st_model = "unavailable"
        return None


def _cosine_similarity(vec1, vec2) -> float:
    """Compute cosine similarity between two vectors."""
    import numpy as np
    dot = np.dot(vec1, vec2)
    norm = np.linalg.norm(vec1) * np.linalg.norm(vec2)
    if norm == 0:
        return 0.0
    return float(dot / norm)


def _extract_entities(text: str) -> set[str]:
    """Extract named entities using spaCy."""
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm")
        doc = nlp(text)
        return {ent.text for ent in doc.ents}
    except Exception:
        return set()


def _extract_numbers(text: str) -> set[str]:
    """Extract all numbers from text."""
    import re
    return set(re.findall(r'\b\d+(?:\.\d+)?%?\b', text))


def check_semantics(state: PipelineState) -> PipelineState:
    """
    Node 7: Validate meaning preservation.
    - Compute cosine similarity between original and rewritten text
    - Check that all named entities and numbers are preserved
    - Flag drifted chunks but do NOT reject them
    """
    original_text = state.get("original_text", "")
    chunks = state.get("noise_applied_chunks",
                state.get("style_applied_chunks",
                state.get("rewritten_chunks", [])))

    # Assemble final text for comparison
    final_text = "\n\n".join(c["text"] for c in chunks)
    warnings: list[str] = state.get("warnings", [])

    # Semantic similarity
    model = _load_st_model()
    similarity = 0.0

    if model and model != "unavailable":
        try:
            embeddings = model.encode([original_text, final_text])
            similarity = _cosine_similarity(embeddings[0], embeddings[1])
            log.info("semantic_similarity", score=round(similarity, 4))

            if similarity < settings.SEMANTIC_SIMILARITY_THRESHOLD:
                warnings.append(
                    f"Semantic similarity ({similarity:.2f}) below threshold "
                    f"({settings.SEMANTIC_SIMILARITY_THRESHOLD}). "
                    "Output may have drifted from original meaning."
                )

                # Identify which chunks drifted most
                drifted_ids = []
                for chunk in chunks:
                    original_chunk = chunk.get("original_text", chunk["text"])
                    chunk_embeddings = model.encode([original_chunk, chunk["text"]])
                    chunk_sim = _cosine_similarity(chunk_embeddings[0], chunk_embeddings[1])
                    if chunk_sim < settings.SEMANTIC_SIMILARITY_THRESHOLD:
                        drifted_ids.append(chunk["id"])

                if drifted_ids:
                    warnings.append(f"Drifted chunks: {', '.join(drifted_ids)}")

        except Exception as e:
            log.warning("semantic_check_failed", error=str(e))
            similarity = -1.0
            warnings.append("Semantic similarity check failed — could not compute")
    else:
        # Fallback: basic word overlap check
        original_words = set(original_text.lower().split())
        final_words = set(final_text.lower().split())
        if original_words:
            overlap = len(original_words & final_words) / len(original_words)
            similarity = overlap
            log.info("semantic_similarity_fallback", overlap=round(overlap, 4))

    # Entity preservation check
    original_entities = _extract_entities(original_text)
    final_entities = _extract_entities(final_text)
    missing_entities = original_entities - final_entities
    if missing_entities:
        warnings.append(f"Missing entities in output: {', '.join(missing_entities)}")

    # Number preservation check
    original_numbers = _extract_numbers(original_text)
    final_numbers = _extract_numbers(final_text)
    missing_numbers = original_numbers - final_numbers
    if missing_numbers:
        warnings.append(f"Missing numbers in output: {', '.join(missing_numbers)}")

    return {
        **state,
        "final_text": final_text,
        "semantic_similarity": round(similarity, 4),
        "warnings": warnings,
    }
