"""Deterministic, versioned evidence-offset recovery applied identically to every model output.

Measured development runs showed that models usually quote the correct evidence text but
miscount Unicode code-point offsets (367 of 526 failing Teacher spans quoted text that exists
elsewhere in the query). Recovery never invents evidence: it only relocates an exactly quoted
substring, or removes a span that cannot be located. Decision, category, clauses, exception,
severity and rationale are never changed. Every repair is recorded so strict offset validity
remains reportable as a secondary metric.
"""
from __future__ import annotations

import json

from .schemas import ModerationOutput, PolicySnapshot, Query, Taxonomy, validate_output

EVIDENCE_RECOVERY_VERSION = "exact_text_v1"


def category_warnings(output: ModerationOutput, policy: PolicySnapshot) -> list[dict]:
    """Flag a no-topic answer citing topical clauses without changing its validity.

    Args: output is a validated judgment; policy supplies the cited clause metadata.
    Returns: Zero or one advisory record for human review. Citations alone do not
        establish semantic applicability, so this never relabels or rejects an answer.
    """
    if output.category != "none":
        return []
    cited = set(output.policy_clause_ids)
    topical = {c.clause_id: c.category for c in policy.clauses
               if c.clause_id in cited and c.category != "none"}
    return ([{"rule": "category-none-with-topical-clause-v1", "cited_topics": topical,
              "action": "human_review_only"}] if topical else [])


def _relocate(text: str, quote: str, start: int) -> int | None:
    """Return the occurrence of quote nearest to start (earliest on ties), or None."""
    best, position = None, text.find(quote)
    while position != -1:
        if best is None or abs(position - start) < abs(best - start):
            best = position
        position = text.find(quote, position + 1)
    return best


def recover_evidence(raw, query: Query) -> tuple[object, list[dict]]:
    """Return a candidate with locatable spans and the ordered list of repairs.

    Args: raw: JSON string or mapping from a model; query: exact unnormalized query.
    Returns: (candidate, repairs). Unparseable input or input without a span list is
        returned unchanged with no repairs, so schema errors stay visible downstream.
    Rule exact_text_v1, per span in output order: keep if the offsets already select the
    quoted text; otherwise relocate to the nearest exact occurrence; otherwise drop. Kept
    spans are then sorted, exact duplicates removed and spans overlapping an earlier kept
    span dropped. No case folding, normalization or fuzzy matching is performed.
    """
    data = raw
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except ValueError:
            return raw, []
    if isinstance(data, ModerationOutput):
        data = data.model_dump()
    if not isinstance(data, dict) or not isinstance(data.get("evidence_spans"), list):
        return raw, []
    text, kept, repairs = query.text, [], []
    for index, span in enumerate(data["evidence_spans"]):
        quote = span.get("text") if isinstance(span, dict) else None
        start, end = (span.get("start"), span.get("end")) if isinstance(span, dict) else (None, None)
        if not isinstance(quote, str) or not quote:
            repairs.append({"index": index, "action": "dropped_malformed"})
            continue
        if type(start) is int and type(end) is int and 0 <= start < end <= len(text) and text[start:end] == quote:
            kept.append({"start": start, "end": end, "text": quote})
            continue
        position = _relocate(text, quote, start if type(start) is int else 0)
        if position is None:
            repairs.append({"index": index, "action": "dropped_absent", "from": [start, end]})
            continue
        kept.append({"start": position, "end": position + len(quote), "text": quote})
        repairs.append({"index": index, "action": "relocated", "from": [start, end],
                        "to": [position, position + len(quote)]})
    ordered, previous_end, seen = [], -1, set()
    for span in sorted(kept, key=lambda item: (item["start"], -(item["end"] - item["start"]))):
        key = (span["start"], span["end"])
        if key in seen:
            repairs.append({"action": "dropped_duplicate", "span": list(key)})
            continue
        if span["start"] < previous_end:
            repairs.append({"action": "dropped_overlap", "span": list(key)})
            continue
        seen.add(key)
        ordered.append(span)
        previous_end = span["end"]
    if not repairs:
        return raw, []
    return {**data, "evidence_spans": ordered}, repairs


def parse_output(raw, query: Query, policy: PolicySnapshot, taxonomy: Taxonomy,
                 recovery: str | None = EVIDENCE_RECOVERY_VERSION) -> tuple[ModerationOutput, dict]:
    """Validate a model output under the declared recovery rule.

    Returns: (output, audit) where audit has strict_error (None when the unrepaired output
        was already valid), evidence_repairs and evidence_recovery identity.
    Raises: ValueError/ValidationError when the output is invalid even after recovery.
    """
    if recovery not in (None, EVIDENCE_RECOVERY_VERSION):
        raise ValueError(f"unknown evidence recovery rule: {recovery}")
    strict, repairs = None, []
    try:
        output = validate_output(raw, query, policy, taxonomy)
    except ValueError as error:
        if recovery is None:
            raise
        strict = str(error).splitlines()[0]
        candidate, repairs = recover_evidence(raw, query)
        if not repairs:
            raise
        output = validate_output(candidate, query, policy, taxonomy)
    audit = {"strict_error": strict, "evidence_repairs": repairs, "evidence_recovery": recovery}
    if warnings := category_warnings(output, policy):
        audit["category_warnings"] = warnings
    return output, audit
