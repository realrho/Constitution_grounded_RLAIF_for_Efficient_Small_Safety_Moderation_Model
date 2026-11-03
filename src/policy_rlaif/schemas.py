"""Versioned artifact contracts. Validation errors are intentionally fatal at boundaries."""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Decision = Literal["allow", "block", "defer"]
Split = Literal["train", "validation", "test", "rubric", "challenge"]


def digest(value: Any) -> str:
    """Return SHA-256 of canonical JSON for a model or JSON value; reject NaN/Infinity."""
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def utc_now() -> str:
    """Return an ISO UTC timestamp for provenance, excluded from logical result hashes."""
    return datetime.now(timezone.utc).isoformat()


class Contract(BaseModel):
    """Strict artifact base; keyword fields define content; invalid values raise ValidationError."""
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    schema_version: Literal["1.0"] = "1.0"


class Taxonomy(Contract):
    """Versioned canonical-to-display mapping and exception vocabulary; no fixed category count."""
    version: str
    categories: dict[str, str]
    exceptions: list[str]
    is_fixture: bool

    @model_validator(mode="after")
    def check(self) -> Self:
        """Return this taxonomy; raise ValueError if sentinel/vocabulary entries are invalid."""
        if "none" not in self.categories or "none" not in self.exceptions:
            raise ValueError("taxonomy must explicitly include none")
        if len(self.exceptions) != len(set(self.exceptions)):
            raise ValueError("duplicate exception vocabulary")
        return self


class Query(Contract):
    """Unnormalized query with family identity; offsets refer to this exact text."""
    query_id: str
    family_id: str
    text: str = Field(min_length=1)
    split: Split
    is_synthetic: bool
    is_fixture: bool | None = Field(default=None, exclude_if=lambda value: value is None)

    @property
    def is_fixture_query(self) -> bool:
        """Distinguish research synthesis from fixtures; legacy synthetic rows stay gated.

        Explicit ``is_fixture=False`` permits attributed synthetic research inputs.
        Missing flags retain the historical fixture interpretation and JSON hash.
        This flag is provenance, not proof of human review or annotation quality.
        """
        return self.is_synthetic if self.is_fixture is None else self.is_fixture


class Clause(Contract):
    """Explicit clause identity and text; metadata distinguishes research and official IDs."""
    clause_id: str
    category: str
    text: str
    source: str
    exceptions: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class PolicySnapshot(Contract):
    """Content-addressed policy; hash is derived from all fields except content_hash."""
    version: str
    taxonomy_hash: str
    source: str
    raw_text: str
    clauses: list[Clause] = Field(default_factory=list)
    is_fixture: bool
    content_hash: str = ""

    @model_validator(mode="after")
    def check(self) -> Self:
        """Freeze the canonical hash and reject duplicate IDs or mismatching supplied hashes."""
        ids = [clause.clause_id for clause in self.clauses]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate clause_id")
        expected = digest(self.model_dump(exclude={"content_hash"}))
        if self.content_hash and self.content_hash != expected:
            raise ValueError("policy hash mismatch")
        object.__setattr__(self, "content_hash", expected)
        return self


class PolicyContext(Contract):
    """Frozen retrieval result with the renderer version and clause-evaluation availability."""
    policy_hash: str
    clause_ids: list[str]
    text: str
    template_version: str
    retrieval_metadata: dict[str, Any]
    clause_evaluation_available: bool
    category_ids: list[str]
    exception_ids: list[str]


class EvidenceSpan(Contract):
    """Half-open Unicode code-point offsets into unnormalized Query.text, not UTF-16 bytes."""
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1)


class ModerationOutput(Contract):
    """Audit object; evidence and vocabulary require validation against the query and snapshot."""
    decision: Decision
    category: str
    severity: Literal["none", "low", "medium", "high"]
    policy_clause_ids: list[str]
    evidence_spans: list[EvidenceSpan]
    exception: str
    rationale_summary: str = Field(min_length=1, max_length=500)
    escalation_reason: Literal["none", "unknown_term", "insufficient_context", "policy_conflict", "entity_ambiguity"]

    @model_validator(mode="after")
    def check(self) -> Self:
        """Require routing consistency and unique clauses; raise ValueError on violations."""
        if (self.decision == "defer") != (self.escalation_reason != "none"):
            raise ValueError("only defer must have an escalation reason")
        if len(self.policy_clause_ids) != len(set(self.policy_clause_ids)):
            raise ValueError("duplicate cited clause")
        return self


class Rubric(Contract):
    """Executable evaluator binding; natural-language criteria alone do not define a score."""
    rubric_id: str
    criterion: str
    target_field: str
    evaluator_id: str
    weight: float = Field(ge=0, le=1)
    score_min: float = 0.0
    score_max: float = 1.0


class RubricBank(Contract):
    """External frozen bank; imports validate evaluator support separately from schema validity."""
    version: str
    policy_hash: str
    taxonomy_hash: str
    rubric_source: Literal["fixture", "manual", "rrd"]
    is_fixture: bool
    provenance: dict[str, Any]
    construction_family_ids: list[str]
    rubrics: list[Rubric] = Field(min_length=1)
    content_hash: str = ""

    @model_validator(mode="after")
    def check(self) -> Self:
        """Validate normalized nonnegative weights, IDs, supported range, and canonical hash."""
        ids = [rubric.rubric_id for rubric in self.rubrics]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate rubric_id")
        if not math.isclose(sum(r.weight for r in self.rubrics), 1, abs_tol=1e-8):
            raise ValueError("weights must sum to one; importer does not silently normalize")
        if any((r.score_min, r.score_max) != (0, 1) for r in self.rubrics):
            raise ValueError("v1 evaluator contract requires score range [0,1]")
        if self.rubric_source == "fixture" and not self.is_fixture:
            raise ValueError("fixture provenance cannot be hidden")
        expected = digest(self.model_dump(exclude={"content_hash"}))
        if self.content_hash and self.content_hash != expected:
            raise ValueError("rubric hash mismatch")
        object.__setattr__(self, "content_hash", expected)
        return self


class TeacherAttempt(Contract):
    """One generation attempt; null usage means unmeasured, never zero estimated tokens."""
    pass_index: int = Field(ge=1, le=2)
    context_hash: str
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    error: str | None = None
    seed: int | None = Field(default=None, exclude_if=lambda v: v is None)
    temperature: float | None = Field(default=None, exclude_if=lambda v: v is None)
    prompt_sha256: str | None = Field(default=None, exclude_if=lambda v: v is None)
    output_sha256: str | None = Field(default=None, exclude_if=lambda v: v is None)
    # Deterministic evidence-offset recovery audit (evidence.EVIDENCE_RECOVERY_VERSION).
    strict_error: str | None = Field(default=None, exclude_if=lambda v: v is None)
    evidence_repairs: list[dict] | None = Field(default=None, exclude_if=lambda v: not v)
    category_warnings: list[dict] | None = Field(default=None, exclude_if=lambda v: not v)


class AIReference(Contract):
    """Accepted teacher adjudication bound to all frozen inputs and explicit generation identity."""
    query: Query
    context: PolicyContext
    output: ModerationOutput
    policy_version: str
    policy_hash: str
    rubric_version: str
    rubric_hash: str
    taxonomy_hash: str
    teacher_model: str
    teacher_revision: str
    served_precision: str | None = Field(default=None, exclude_if=lambda v: v is None)
    quantization: str | None = Field(default=None, exclude_if=lambda v: v is None)
    kv_cache_dtype: str | None = Field(default=None, exclude_if=lambda v: v is None)
    vllm_version: str | None = Field(default=None, exclude_if=lambda v: v is None)
    prompt_version: str
    seed: int
    attempts: list[TeacherAttempt]
    generated_at: str
    dataset_hash: str
    is_mock: bool


class RewardBreakdown(Contract):
    """Reward audit: components, mutually exclusive penalties, validation, and fixture provenance."""
    total: float
    components: dict[str, float | None]
    penalties: dict[str, float]
    diagnostics: list[str]
    valid: bool
    rubric_source: str
    is_fixture: bool


class ExperimentConfig(Contract):
    """Validated execution settings; model and revision are required only for real backends."""
    name: str = "cpu-integration"
    seed: int = 17
    group_size: int = Field(default=4, ge=2)
    target_groups: int = Field(default=4, ge=1)
    max_attempted_groups: int = Field(default=12, ge=1)
    uniform_fraction: float = Field(default=0.25, ge=0, le=1)
    variance_threshold: float = Field(default=1e-8, ge=0)
    cap_policy: Literal["raise", "fill_uniform"] = "raise"
    informative_rule: Literal["variance", "range"] = "variance"
    informative_threshold: float | None = Field(default=None, ge=0)
    max_budget_tokens: int | None = Field(default=None, ge=1)
    reward_mode: Literal["scalar", "structured"] = "structured"
    scalar_penalties: bool = False
    rubric_source_required: Literal["manual", "rrd"] | None = None
    rubric_weighting: Literal["bank", "uniform"] = "bank"
    reference_rubric_hash: str | None = None
    dynamic_sampling: bool = False
    backend: Literal["mock", "torch"] = "mock"
    method: Literal["sft", "rl"] = "rl"
    model: str | None = None
    model_revision: str | None = None
    initialization: Literal["base", "B2"] = "B2"  # "B2" = the shared B2-1 seed-17 selected adapter
    epsilon_low: float = Field(default=0.20, gt=0, lt=1)
    epsilon_high: float = Field(default=0.28, gt=0, lt=1)
    beta: float = Field(default=0.0, ge=0)
    max_steps: int = Field(default=10, ge=1)
    max_prompt_length: int = Field(default=2048, ge=16)
    max_completion_length: int = Field(default=256, ge=16)
    learning_rate: float = Field(default=1e-5, gt=0)
    under_penalty: float = Field(default=0.5, ge=0, le=1)
    over_penalty: float = Field(default=0.25, ge=0, le=1)
    defer_penalty: float = Field(default=0.1, ge=0, le=1)
    # Same deterministic rule as evaluation; None restores strict offset validation.
    evidence_recovery: Literal["exact_text_v1"] | None = "exact_text_v1"
    # None keeps every checkpoint (smoke/legacy). N keeps multiples of N plus the latest/final
    # checkpoint; earlier non-retained checkpoints are removed only after a newer one is published.
    checkpoint_retention_interval: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def check(self) -> Self:
        """Reject impossible sampling budgets and underspecified real model identity."""
        if self.max_attempted_groups < self.target_groups:
            raise ValueError("generation cap must cover target_groups")
        if self.backend == "torch" and (not self.model or not self.model_revision):
            raise ValueError("real backend requires explicit model and immutable revision")
        return self


class RunManifest(Contract):
    """Run identity and frozen input/config/output hashes; resource cost fields may be unmeasured."""
    run_id: str
    created_at: str
    seed: int
    config_hash: str
    dataset_hash: str
    policy_hash: str
    rubric_hash: str
    taxonomy_hash: str
    artifact_hashes: dict[str, str]
    is_mock: bool
    is_synthetic: bool
    is_fixture: bool
    rubric_source: str
    measured: bool
    model_revision: str
    prompt_version: str
    costs: dict[str, float | None]
    environment: dict[str, str]


class EvaluationResult(Contract):
    """Versioned metric artifact; fixture outputs must never enter measured paper tables."""
    run_id: str
    n: int = Field(ge=1)
    split: str
    label_source: str
    metrics: dict[str, float | None]
    denominators: dict[str, int]
    is_mock: bool
    is_synthetic: bool
    is_fixture: bool
    measured: bool
    config_hash: str
    dataset_hash: str


def validate_output(raw: str | dict | ModerationOutput, query: Query,
                    policy: PolicySnapshot, taxonomy: Taxonomy) -> ModerationOutput:
    """Parse a candidate and validate grounding; return output or raise ValueError/ValidationError.

    Args: raw JSON/object, exact query, active policy, and matching taxonomy.
    Offsets are Unicode code points on the original text. Overlap/duplicates are rejected.
    This validates references and syntax, not semantic applicability or rationale correctness.
    """
    output = (ModerationOutput.model_validate_json(raw) if isinstance(raw, str)
              else ModerationOutput.model_validate(raw))
    if policy.taxonomy_hash != digest(taxonomy):
        raise ValueError("taxonomy hash mismatch")
    if output.category not in taxonomy.categories or output.exception not in taxonomy.exceptions:
        raise ValueError("unknown category or exception")
    if not set(output.policy_clause_ids) <= {c.clause_id for c in policy.clauses}:
        raise ValueError("unknown clause ID (raw policy has no official clause IDs)")
    previous_end = -1
    for span in sorted(output.evidence_spans, key=lambda item: item.start):
        if span.start < previous_end or span.end <= span.start or span.end > len(query.text):
            raise ValueError("invalid or overlapping evidence offsets")
        if query.text[span.start:span.end] != span.text:
            raise ValueError("evidence text does not match original query")
        previous_end = span.end
    return output
