"""Closed evaluator vocabulary: model-authored criteria cannot execute arbitrary code."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..schemas import ModerationOutput, PolicySnapshot, Taxonomy


@dataclass(frozen=True)
class Evaluator:
    """Bind an identifier, target field, public semantics, and a pure scoring function."""

    target: str
    description: str
    score: Callable[[ModerationOutput, ModerationOutput], float]


def _label_match(field: str, label: str) -> Callable:
    """Return binary agreement on presence of one label, including both-absent agreement."""
    def score(candidate: ModerationOutput, reference: ModerationOutput) -> float:
        """Compare whether candidate and reference assign the supplied label."""
        return float((getattr(candidate, field) == label) == (getattr(reference, field) == label))
    return score


def _set_direction(field: str, direction: str, *, legacy_empty: bool = False) -> Callable:
    """Return precision/recall on clause IDs or Unicode evidence positions."""
    def score(candidate: ModerationOutput, reference: ModerationOutput) -> float:
        """Return directional overlap; omission of nonempty reference evidence scores zero."""
        from ..rewards import evidence_positions
        predicted = set(candidate.policy_clause_ids) if field == "clause" else evidence_positions(candidate)
        expected = set(reference.policy_clause_ids) if field == "clause" else evidence_positions(reference)
        if not predicted and expected and not legacy_empty:
            return 0.0
        denominator = predicted if direction == "precision" else expected
        return len(predicted & expected) / len(denominator) if denominator else 1.0
    return score


def evaluator_catalog(policy: PolicySnapshot, taxonomy: Taxonomy) -> dict[str, Evaluator]:
    """Return supported field and atomic evaluators for a frozen policy/taxonomy.

    The functions measure reference agreement, not independent semantic truth. The
    descriptions are supplied to both construction filters and the frozen Teacher.
    No identifier is interpreted as a Python import or executable expression.
    """
    from ..rewards import EVALUATORS
    definitions = {
        "decision": "1 iff decisions are identical, otherwise 0.",
        "category": "1 iff primary category IDs are identical, otherwise 0.",
        "severity": "1 - absolute ordinal distance / 3 for none=0, low=1, medium=2, high=3.",
        "clause": "Set F1 over cited clause IDs; empty/empty=1 and exactly one empty=0.",
        "evidence": "Set F1 over Unicode code-point evidence positions; empty/empty=1 and exactly one empty=0.",
        "exception": "1 iff exception IDs are identical, otherwise 0.",
        "escalation": "1 iff escalation reasons are identical, otherwise 0.",
    }
    catalog = {key: Evaluator(key.split(".")[0], definitions[key.split(".")[0]], value)
               for key, value in EVALUATORS.items() if policy.clauses or key != "clause.v1"}
    fields = {"decision": ("allow", "block", "defer"), "category": tuple(taxonomy.categories),
              "exception": tuple(taxonomy.exceptions),
              "escalation_reason": ("none", "unknown_term", "insufficient_context", "policy_conflict", "entity_ambiguity")}
    for field, labels in fields.items():
        target = "escalation" if field == "escalation_reason" else field
        for label in labels:
            catalog[f"{target}.label.{label}.v2"] = Evaluator(
                target, f"1 iff candidate and reference agree on whether {field} equals {label}; otherwise 0. "
                "Both-absent agreement scores 1; this is not an independent semantic judgment.", _label_match(field, label))
    for field in ("clause", "evidence"):
        if field == "clause" and not policy.clauses:
            continue
        for direction in ("precision", "recall"):
            catalog[f"{field}.{direction}.v2"] = Evaluator(
                field, f"{direction} of {'cited clause IDs' if field == 'clause' else 'Unicode evidence positions'} "
                "against the reference; legacy v2 empty denominator scores 1.",
                _set_direction(field, direction, legacy_empty=True))
            catalog[f"{field}.{direction}.v3"] = Evaluator(
                field, f"{direction} of {'cited clause IDs' if field == 'clause' else 'Unicode evidence positions'} "
                "against the reference; empty prediction with nonempty reference scores 0; both empty score 1.",
                _set_direction(field, direction))
    return catalog
