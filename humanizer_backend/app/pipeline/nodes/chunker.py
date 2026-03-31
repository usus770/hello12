"""Smart sentence-aware chunker using spaCy NLP."""

import structlog
from app.pipeline.state import PipelineState, Chunk
from app.utils.text_utils import chunk_id, split_sentences_basic

log = structlog.get_logger()

# Try to load spaCy — graceful fallback if not installed yet
_nlp = None

def _get_nlp():
    global _nlp
    if _nlp is None:
        try:
            import spacy
            _nlp = spacy.load("en_core_web_sm")
            log.info("spacy_loaded", model="en_core_web_sm")
        except Exception as e:
            log.warning("spacy_unavailable", error=str(e), fallback="basic_splitter")
            _nlp = "unavailable"
    return _nlp


# Keywords that help classify chunk type
CONCLUSORY_MARKERS = {"in summary", "to conclude", "overall", "finally", "in short", "ultimately"}
TRANSITIONAL_MARKERS = {"however", "moreover", "furthermore", "in contrast", "on the other hand", "nevertheless"}
ARGUMENTATIVE_MARKERS = {"because", "therefore", "thus", "hence", "consequently", "as a result", "this suggests"}
DESCRIPTIVE_MARKERS = {"appears", "looks", "seems", "characterized by", "features", "consists of"}


def classify_chunk(text: str) -> str:
    """Classify a chunk into a semantic type."""
    lower = text.lower()
    if any(m in lower for m in CONCLUSORY_MARKERS):
        return "conclusory"
    if any(m in lower for m in TRANSITIONAL_MARKERS):
        return "transitional"
    if any(m in lower for m in ARGUMENTATIVE_MARKERS):
        return "argumentative"
    if any(m in lower for m in DESCRIPTIVE_MARKERS):
        return "descriptive"
    return "factual"


def chunk_text(state: PipelineState) -> PipelineState:
    """
    Node 1: Split text into semantic chunks of 3-5 sentences.
    Uses spaCy for proper sentence segmentation, falls back to regex.
    """
    text = state["original_text"]
    nlp = _get_nlp()

    # Sentence segmentation
    if nlp and nlp != "unavailable":
        doc = nlp(text)
        sentences = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    else:
        sentences = split_sentences_basic(text)

    if not sentences:
        return {**state, "chunks": [], "error": "No sentences found in input"}

    # Group sentences into chunks of 3-5
    chunks: list[Chunk] = []
    cluster_size = min(4, max(2, len(sentences) // max(1, len(sentences) // 4)))

    for i in range(0, len(sentences), cluster_size):
        group = sentences[i:i + cluster_size]
        combined = " ".join(group)
        indices = list(range(i, min(i + cluster_size, len(sentences))))

        chunk: Chunk = {
            "id": chunk_id(combined),
            "text": combined,
            "chunk_type": classify_chunk(combined),
            "sentence_indices": indices,
            "original_text": combined,
        }
        chunks.append(chunk)

    log.info("chunking_complete", num_chunks=len(chunks), num_sentences=len(sentences))

    return {**state, "chunks": chunks}
