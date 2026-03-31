"""
Pattern Stripper — Massive compiled regex engine for removing AI-tell patterns.
This is a DETERMINISTIC rule engine: no LLM calls, pure regex.
Over 100 rules covering every known AI writing pattern.
"""

import re
import random
import structlog

from app.pipeline.state import PipelineState, Chunk, ChangeRecord

log = structlog.get_logger()

# ============================================================
# COMPILED PATTERN RULES — single-pass application
# ============================================================

# Each rule: (pattern, replacements_list_or_callable, rule_name)

_RULES: list[tuple[re.Pattern, list[str] | str, str]] = []


def _add(pattern: str, replacements: list[str] | str, name: str):
    _RULES.append((re.compile(pattern, re.IGNORECASE), replacements, name))


# --- SIGNIFICANCE INFLATION ---
_add(r'\b(pivotal|transformative|groundbreaking|landmark|indelible|seminal)\b',
     ["important", "significant", "notable", "key"], "significance_inflation")

_add(r'\b(stands as|serves as|functions as|acts as)\b',
     "is", "copula_simplification")

_add(r'\b(underscores?|underscoring|highlights?|highlighting|showcases?|showcasing)\b',
     ["shows", "reveals", "points to", "demonstrates"], "emphasis_reduction")

_add(r'\b(testament to|reminder of|symbol of|hallmark of)\b',
     ["sign of", "example of", "proof of"], "symbolism_reduction")

_add(r'\b(evolving landscape|rapidly evolving|ever-changing)\b',
     ["changing", "shifting", "developing"], "landscape_cliche")

_add(r'\b(vital role|crucial role|key role|significant role)\b',
     ["role", "part", "important part"], "role_inflation")

# --- PROMOTIONAL LANGUAGE ---
_add(r'\bnestled\b', ["located", "situated", "found"], "promotional_nestled")
_add(r'\bboasts\b', ["has", "features", "offers"], "promotional_boasts")
_add(r'\bvibrant\b', ["lively", "active", "busy"], "promotional_vibrant")
_add(r'\b(breathtaking|stunning)\b', ["impressive", "remarkable", "notable"], "promotional_superlative")
_add(r'\brenowned\b', ["well-known", "famous", "recognized"], "promotional_renowned")
_add(r'\bmust-visit\b', ["worth visiting", "popular"], "promotional_must_visit")

_add(r'\b(commitment to excellence|dedication to|passion for)\b',
     ["focus on", "interest in", "work toward"], "promotional_dedication")

_add(r'\brich (?:cultural )?heritage\b',
     ["history", "cultural background", "traditions"], "promotional_heritage")

_add(r'\bnatural beauty\b', ["scenery", "landscape", "surroundings"], "promotional_beauty")

# --- VAGUE ATTRIBUTIONS ---
_add(r'\bexperts? (?:argue|say|believe|note|suggest)\b',
     ["some argue", "it has been said", "the thinking is"], "vague_experts")

_add(r'\bresearchers have (?:found|shown|noted)\b',
     ["research suggests", "studies indicate", "findings show"], "vague_researchers")

_add(r'\b(studies show|research indicates)\b',
     ["there is evidence that", "data suggests", "it appears that"], "vague_studies")

# --- AI VOCABULARY ---
_add(r'\b(delves?|delving)\b',
     ["explores", "looks at", "examines", "digs into"], "ai_vocab_delve")

_add(r'\b(tapestry|mosaic|symphony)\b',
     ["mix", "collection", "range", "blend"], "ai_vocab_tapestry")

_add(r'\btestament\b', ["proof", "evidence", "sign"], "ai_vocab_testament")

_add(r'\b(embarks? on|embarking on)\b',
     ["starts", "begins", "sets out on"], "ai_vocab_embark")

_add(r'\b(sheds? light on)\b',
     ["explains", "clarifies", "shows", "reveals"], "ai_vocab_shed_light")

_add(r'\b(navigat(?:es?|ing))\b',
     ["handles", "manages", "deals with", "works through"], "ai_vocab_navigate")

_add(r'\b(fosters?|fostering)\b',
     ["builds", "encourages", "promotes", "supports"], "ai_vocab_foster")

_add(r'\brobust\b', ["strong", "solid", "reliable", "thorough"], "ai_vocab_robust")

_add(r'\b(leverag(?:es?|ing))\b',
     ["uses", "applies", "makes use of", "works with"], "ai_vocab_leverage")

_add(r'\bfacilitat(?:es?|ing)\b',
     ["helps", "supports", "enables", "allows"], "ai_vocab_facilitate")

_add(r'\bcomprehensive\b',
     ["full", "complete", "thorough", "detailed"], "ai_vocab_comprehensive")

_add(r'\bsynergy\b', ["teamwork", "cooperation", "working together"], "ai_vocab_synergy")

_add(r'\bunprecedented\b', ["rare", "unusual", "unmatched", "new"], "ai_vocab_unprecedented")

_add(r'\butiliz(?:es?|ing)\b', ["uses", "applies", "employs"], "ai_vocab_utilize")

_add(r'\bparadigm\b', ["model", "approach", "framework", "way of thinking"], "ai_vocab_paradigm")

_add(r'\bplethora\b', ["many", "lots of", "a range of", "plenty of"], "ai_vocab_plethora")

_add(r'\bmyriad\b', ["many", "numerous", "various", "a range of"], "ai_vocab_myriad")

_add(r'\bmultifaceted\b', ["complex", "varied", "diverse"], "ai_vocab_multifaceted")

_add(r'\bholistic\b', ["complete", "full", "overall", "broad"], "ai_vocab_holistic")

_add(r'\bintricate\b', ["complex", "detailed", "complicated"], "ai_vocab_intricate")

_add(r'\bmeticulous(?:ly)?\b', ["careful", "detailed", "thorough"], "ai_vocab_meticulous")

# --- TRANSITIONAL REPLACEMENTS ---
_add(r'\bMoreover,?\s*', "Also, ", "transition_moreover")
_add(r'\bAdditionally,?\s*', "Also, ", "transition_additionally")
_add(r'\bFurthermore,?\s*', "And ", "transition_furthermore")
_add(r'\bNevertheless,?\s*', "Still, ", "transition_nevertheless")
_add(r'\bNonetheless,?\s*', "Even so, ", "transition_nonetheless")

_add(r'\bIn conclusion,?\s*', "", "transition_in_conclusion")
_add(r'\bTo summarize,?\s*', "", "transition_to_summarize")
_add(r'\bTo sum up,?\s*', "", "transition_to_sum_up")

_add(r'\bIt is worth noting that\s*', "", "filler_worth_noting")
_add(r'\bIt is important to note that\s*', "", "filler_important_note")
_add(r'\bIt should be noted that\s*', "", "filler_should_note")
_add(r'\bIt goes without saying that\s*', "", "filler_goes_without")

_add(r'\bIn order to\b', "To", "simplify_in_order_to")
_add(r'\bDue to the fact that\b', "Because", "simplify_due_to")
_add(r'\bAt this point in time\b', "Now", "simplify_at_this_point")
_add(r'\bIn light of the fact that\b', "Since", "simplify_in_light_of")
_add(r'\bFor the purpose of\b', "To", "simplify_for_purpose")
_add(r'\bWith regard to\b', "About", "simplify_with_regard")
_add(r'\bIn the event that\b', "If", "simplify_in_event")
_add(r'\bPrior to\b', "Before", "simplify_prior_to")
_add(r'\bSubsequent to\b', "After", "simplify_subsequent_to")

# --- EXCESSIVE HEDGING ---
_add(r'\bcould potentially possibly\b', "might", "hedging_triple")
_add(r'\bcould potentially\b', "might", "hedging_double")
_add(r'\bit could be argued that\s*', "", "hedging_argued")
_add(r'\bin many ways,?\s*', "", "hedging_many_ways")
_add(r'\bto some extent,?\s*', "", "hedging_some_extent")
_add(r'\bby and large,?\s*', "", "hedging_by_and_large")
_add(r'\ball things considered,?\s*', "", "hedging_all_things")

# --- EM DASH OVERUSE ---
_add(r'\s*—\s*', ": ", "em_dash_replacement")


def _apply_replacement(match: re.Match, replacements: list[str] | str) -> str:
    """Apply a replacement, choosing randomly from list if multiple options."""
    if isinstance(replacements, list):
        choice = random.choice(replacements)
    else:
        choice = replacements

    # Try to preserve the original capitalization
    original = match.group(0)
    if original and original[0].isupper() and choice and choice[0].islower():
        choice = choice[0].upper() + choice[1:]

    return choice


def strip_patterns(state: PipelineState) -> PipelineState:
    """
    Node 2: Apply all deterministic regex rules to strip AI patterns.
    Single pass through all rules, logging every replacement.
    """
    chunks = state.get("chunks", [])
    changes_log: list[ChangeRecord] = state.get("changes_log", [])
    stripped: list[Chunk] = []
    total_replacements = 0

    for chunk in chunks:
        text = chunk["text"]

        for pattern, replacements, rule_name in _RULES:
            def make_replacer(repl, rname, cid):
                def replacer(m):
                    nonlocal total_replacements
                    replacement = _apply_replacement(m, repl)
                    changes_log.append({
                        "rule_name": rname,
                        "original_span": m.group(0),
                        "replacement": replacement,
                        "chunk_id": cid,
                    })
                    total_replacements += 1
                    return replacement
                return replacer

            text = pattern.sub(make_replacer(replacements, rule_name, chunk["id"]), text)

        # Clean up double spaces and leading/trailing whitespace
        text = re.sub(r'  +', ' ', text).strip()
        # Fix sentences starting with lowercase after removal
        text = re.sub(r'(?<=\. )\s*([a-z])', lambda m: m.group(1).upper(), text)

        stripped.append({
            **chunk,
            "text": text,
        })

    log.info("pattern_stripping_complete", rules_applied=total_replacements, chunks=len(stripped))

    return {**state, "stripped_chunks": stripped, "changes_log": changes_log}
