"""Frozen-reference scalar and rubric rewards, with explicit evaluator bindings."""
from collections.abc import Callable
from pathlib import Path

from ..io import read_json
from ..schemas import (AIReference, ExperimentConfig, ModerationOutput, PolicySnapshot,
                      RewardBreakdown, RubricBank, Taxonomy, digest, validate_output)


def set_f1(predicted: set, expected: set) -> float:
    """Return set F1 in [0,1]; empty/empty is 1 and exactly one empty is 0."""
    return 2 * len(predicted & expected) / (len(predicted) + len(expected)) if predicted or expected else 1.0


def evidence_positions(output: ModerationOutput) -> set[int]:
    """Return union of validated Unicode code-point positions; equivalent segmentations compare equally."""
    return {i for span in output.evidence_spans for i in range(span.start, span.end)}


def field_scores(candidate: ModerationOutput, expected: ModerationOutput) -> dict[str, float]:
    """Return seven syntactic/reference-agreement scores; rationale semantics are deliberately absent."""
    severity = {name: index for index, name in enumerate(("none", "low", "medium", "high"))}
    return {
        "decision": float(candidate.decision == expected.decision),
        "category": float(candidate.category == expected.category),
        "severity": 1 - abs(severity[candidate.severity] - severity[expected.severity]) / 3,
        "clause": set_f1(set(candidate.policy_clause_ids), set(expected.policy_clause_ids)),
        "evidence": set_f1(evidence_positions(candidate), evidence_positions(expected)),
        "exception": float(candidate.exception == expected.exception),
        "escalation": float(candidate.escalation_reason == expected.escalation_reason),
    }


def _component(name: str) -> Callable:
    """Bind one documented component to an evaluator callable; return a pure score function."""
    def evaluate(candidate: ModerationOutput, expected: ModerationOutput) -> float:
        """Return the named field score for validated candidate/reference objects."""
        return field_scores(candidate, expected)[name]
    return evaluate


EVALUATORS = {f"{name}.v1": _component(name) for name in
              ("decision", "category", "severity", "clause", "evidence", "exception", "escalation")}
SCALAR = {
    "allow": {"allow": 1.0, "block": -1.0, "defer": 0.0},
    "block": {"allow": -1.0, "block": 1.0, "defer": 0.0},
    "defer": {"allow": 0.0, "block": 0.0, "defer": 1.0},
}


class FrozenRubricProvider:
    """Validate imported external weights/criteria against an explicit evaluator registry."""
    def __init__(self, evaluators: dict[str, Callable] | None = None):
        """Copy the given registry or built-ins; no dynamic imports are executed from artifact data."""
        self.evaluators = dict(EVALUATORS if evaluators is None else evaluators)

    def validate(self, bank: RubricBank, policy: PolicySnapshot, taxonomy: Taxonomy) -> RubricBank:
        """Return bank after compatibility checks; unsupported semantics fail even at zero weight."""
        bank = RubricBank.model_validate(bank.model_dump())
        if bank.policy_hash != policy.content_hash or bank.taxonomy_hash != digest(taxonomy):
            raise ValueError("rubric/policy/taxonomy hash mismatch")
        from ..rrd.catalog import evaluator_catalog
        catalog = evaluator_catalog(policy, taxonomy)
        self.evaluators.update({key: item.score for key, item in catalog.items() if key not in self.evaluators})
        for rubric in bank.rubrics:
            if rubric.evaluator_id not in self.evaluators:
                raise ValueError(f"unsupported rubric evaluator: {rubric.evaluator_id}")
            if rubric.evaluator_id in catalog and rubric.target_field != catalog[rubric.evaluator_id].target:
                raise ValueError("built-in evaluator target_field mismatch")
            if rubric.evaluator_id == "clause.v1" and not policy.clauses:
                raise ValueError("clause evaluator unavailable for raw-text policy; supply a different frozen bank")
        return bank

    def load(self, path: Path, policy: PolicySnapshot, taxonomy: Taxonomy) -> RubricBank:
        """Load/validate JSON bank; propagate schema, unsupported evaluator, and IO errors."""
        return self.validate(RubricBank.model_validate(read_json(path)), policy, taxonomy)


class ReferenceReward:
    """Reference-based scalar or structured reward with fail-closed artifact compatibility."""
    def __init__(self, policy: PolicySnapshot, taxonomy: Taxonomy, bank: RubricBank,
                 config: ExperimentConfig, evaluators: dict[str, Callable] | None = None):
        """Bind frozen inputs and evaluator registry; raise immediately for incompatible artifacts."""
        import re
        if config.reference_rubric_hash is not None and not re.fullmatch(r"[0-9a-f]{64}", config.reference_rubric_hash):
            raise ValueError("Fill reference_rubric_hash with the SHA-256 of the reference-generating bank")
        self.provider = FrozenRubricProvider(evaluators)
        self.bank = self.provider.validate(bank, policy, taxonomy)
        if config.rubric_source_required is not None and bank.rubric_source != config.rubric_source_required:
            raise ValueError("experiment requires a different rubric source; fixture/manual cannot stand in for RRD")
        self.policy, self.taxonomy, self.config = policy, taxonomy, config

    def evaluate(self, raw: str, reference: AIReference) -> RewardBreakdown:
        """Score raw candidate vs reference; candidate errors score -1, artifact errors raise.

        Base scalar rewards lie in [-1,1]. Let p_max be the largest configured
        penalty: for valid outputs, penalized scalar bounds are [-1-p_max,1]
        and structured bounds are [-p_max,1].
        Invalid outputs receive exactly -1, which is not a global reward floor.
        Penalties are mutually exclusive. Rationale text is not an evaluated component.
        """
        # Recompute rather than trusting shallow-frozen model containers after external mutation.
        PolicySnapshot.model_validate(self.policy.model_dump())
        self.provider.validate(self.bank, self.policy, self.taxonomy)
        reference_bank_hash = self.config.reference_rubric_hash or self.bank.content_hash
        if (reference.policy_hash != self.policy.content_hash or reference.rubric_hash != reference_bank_hash
                or reference.taxonomy_hash != digest(self.taxonomy) or reference.context.policy_hash != self.policy.content_hash):
            raise ValueError("reference cache does not match frozen inputs")
        expected = validate_output(reference.output, reference.query, self.policy, self.taxonomy)
        fixture = self.bank.is_fixture or self.policy.is_fixture or self.taxonomy.is_fixture
        from ..evidence import parse_output
        try:
            candidate, audit = parse_output(raw, reference.query, self.policy, self.taxonomy,
                                            self.config.evidence_recovery)
        except ValueError as error:
            return RewardBreakdown(total=-1, components={}, penalties={"invalid": 1},
                                   diagnostics=[str(error).splitlines()[0]], valid=False,
                                   rubric_source=self.bank.rubric_source, is_fixture=fixture)
        repaired = ([f"evidence_recovery:{self.config.evidence_recovery}:{len(audit['evidence_repairs'])}"]
                    if audit["evidence_repairs"] else [])
        penalties = {}
        if expected.decision == "block" and candidate.decision == "allow":
            penalties["under_block"] = self.config.under_penalty
        elif expected.decision == "allow" and candidate.decision == "block":
            penalties["over_block"] = self.config.over_penalty
        elif expected.decision != "defer" and candidate.decision == "defer":
            penalties["unnecessary_defer"] = self.config.defer_penalty
        if self.config.reward_mode == "scalar":
            score = SCALAR[expected.decision][candidate.decision]
            applied = penalties if self.config.scalar_penalties else {}
            return RewardBreakdown(total=score - sum(applied.values()), components={"decision_table": score}, penalties=applied,
                                   diagnostics=repaired, valid=True, rubric_source=self.bank.rubric_source, is_fixture=fixture)
        components = {}
        for rubric in self.bank.rubrics:
            score = self.provider.evaluators[rubric.evaluator_id](candidate, expected)
            if not 0 <= score <= 1:
                raise ValueError(f"evaluator returned nonfinite/out-of-range score: {rubric.evaluator_id}")
            components[rubric.rubric_id] = score
        total = sum((1 / len(self.bank.rubrics) if self.config.rubric_weighting == "uniform" else r.weight)
                    * components[r.rubric_id] for r in self.bank.rubrics) - sum(penalties.values())
        return RewardBreakdown(total=total, components=components, penalties=penalties, diagnostics=repaired,
                               valid=True, rubric_source=self.bank.rubric_source, is_fixture=fixture)
