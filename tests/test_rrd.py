"""Construction, numerical, leakage, and frozen-artifact regression tests."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from policy_rlaif.io import read_json
from policy_rlaif.models.service import ServiceConfig
from policy_rlaif.constitution import FileConstitutionProvider
from policy_rlaif.rrd.construction import (ConstructionConfig, ConstructionDataset,
                                         ConstructionSample, construct_bank)
from policy_rlaif.rrd.weighting import WeightingConfig, compute_weights
from policy_rlaif.schemas import ModerationOutput, Query, Taxonomy, digest

ROOT = Path(__file__).resolve().parents[1]


class ScriptedService:
    """Explicit test-only model boundary with controllable generation failures."""

    model, revision, is_mock = "unit-test-model", "fixture", True

    def __init__(self, malformed=False, misaligned=False, over_limit_stage=None):
        """Store fault modes and an empty call ledger."""
        self.calls, self.malformed, self.misaligned = [], malformed, misaligned
        self.schemas, self.over_limit_stage = [], over_limit_stage

    def generate(self, system, payload, seed, *, response_schema=None):
        """Emit deterministic protocol responses; never issue a network request."""
        if response_schema != payload["response_schema"]:
            raise ValueError("construction must send its validation schema to structured decoding")
        self.schemas.append((payload["stage"], response_schema))
        self.calls.append({"stage": payload["stage"], "seed": seed, "is_mock": True})
        if self.malformed:
            return '{"unexpected": true}', {}
        if payload["stage"] == "propose":
            response = {"candidates": [dict(criterion=f"Match the reference {field} field.",
                evaluator_id=f"{field}.v1", clause_ids=["FIX-1"], positive_case="Same field as reference.",
                negative_case="Different field from reference.", rationale="Reference agreement only.")
                for field in ("decision", "category", "severity")]}
        elif payload["stage"] == "decompose":
            response = {"candidates": []}
        else:
            response = dict(keep=not self.misaligned, reason="Executable reference-field agreement.",
                            evidence_family_ids=[payload["examples"][0]["query"]["family_id"]])
        if payload["stage"] == self.over_limit_stage:
            response = {"candidates": [dict(criterion="Match the reference decision field.",
                evaluator_id="decision.v1", clause_ids=["FIX-1"], positive_case="Same decision.",
                negative_case="Different decision.", rationale="Unit fixture only.")]
                * (payload["max_candidates"] + 1)}
        return json.dumps(response), {"input_tokens": None, "output_tokens": None}


class RRDTest(unittest.TestCase):
    """Verify invariant failures and an entire fixture construction/export/reload path."""

    def setUp(self):
        """Create independent references and rollouts with known, nonduplicate scores."""
        self.taxonomy = Taxonomy.model_validate(read_json(ROOT / "data/examples/taxonomy.json"))
        self.policy = FileConstitutionProvider().load(ROOT / "data/examples/policy.json", self.taxonomy)
        expected = ModerationOutput(decision="allow", category="none", severity="none", policy_clause_ids=[],
            evidence_spans=[], exception="none", rationale_summary="Test reference.", escalation_reason="none")
        responses = [expected.model_dump_json()]
        for key, value in (("decision", "block"), ("category", "fixture_risk"), ("severity", "high")):
            responses.append(expected.model_copy(update={key: value}).model_dump_json())
        self.dataset = ConstructionDataset(policy_hash=self.policy.content_hash, taxonomy_hash=digest(self.taxonomy),
            reference_model="unit-reference", reference_revision="fixture", response_model="unit-response",
            response_revision="fixture", is_fixture=True, samples=[ConstructionSample(
                query=Query(query_id=f"q{i}", family_id=f"f{i}", text=f"query {i}", split="rubric", is_synthetic=True),
                reference=expected, responses=responses) for i in range(2)])
        self.config = ConstructionConfig(required_targets=["decision", "category", "severity"],
                                         require_all_categories=False, max_depth=1)

    def test_known_covariance_weights(self):
        """Independent equal-variance columns yield equal weights and the correct covariance."""
        scores = [[0, 0], [1, 0], [0, 1], [1, 1]]
        result = compute_weights(scores, ["a", "b"], ["0", "1", "2", "3"], WeightingConfig(ridge=0))
        np.testing.assert_allclose(result["covariance"], np.eye(2) / 3)
        np.testing.assert_allclose(result["weights"], [0.5, 0.5])

    def test_weighting_rejects_invalid_inputs(self):
        """Nonfinite, constant, duplicate, singular and mismatched data never get fallback weights."""
        for matrix in ([[0, float("nan")], [1, 1]], [[0, 0], [0, 1]], [[0, 0], [1, 1]]):
            with self.assertRaises(ValueError):
                compute_weights(matrix, ["a", "b"], ["0", "1"], WeightingConfig())
        with self.assertRaisesRegex(ValueError, "singular"):
            compute_weights([[0, 1], [1, 0]], ["a", "b"], ["0", "1"], WeightingConfig(ridge=0))
        with self.assertRaisesRegex(ValueError, "unique"):
            compute_weights([[0], [1]], ["a"], ["0", "0"], WeightingConfig())

    def test_negative_weights_are_not_clipped(self):
        """A correlated unequal-scale matrix can yield negative WU weights; require a decision."""
        matrix = [[0, 0], [0.1, 0.4], [0.2, 0.8], [0.3, 0.9]]
        with self.assertRaisesRegex(ValueError, "negative"):
            compute_weights(matrix, ["a", "b"], list("abcd"), WeightingConfig())

    def test_corrected_empty_precision_is_versioned(self):
        """Omitting reference evidence scores zero in v3; frozen v2 remains reproducible."""
        from policy_rlaif.rrd.catalog import evaluator_catalog, _set_direction
        candidate = self.dataset.samples[0].reference
        reference = candidate.model_copy(update={"policy_clause_ids": ["FIX-1"]})
        self.assertEqual(_set_direction("clause", "precision")(candidate, reference), 0)
        self.assertEqual(_set_direction("clause", "precision")(candidate, candidate), 1)
        catalog = evaluator_catalog(self.policy, self.taxonomy)
        self.assertEqual(catalog["clause.precision.v2"].score(candidate, reference), 1)
        self.assertEqual(catalog["clause.precision.v3"].score(candidate, reference), 0)

    def test_negative_weight_removal_and_rare_weight_cap_are_audited(self):
        """Correlated removal is deterministic; shrinkage/caps reduce rare-score dominance."""
        matrix = [[0, 0], [0.1, 0.4], [0.2, 0.8], [0.3, 0.9]]
        config = WeightingConfig(negative_weight_rule="drop_correlated")
        result = compute_weights(matrix, ["a", "b"], list("abcd"), config)
        self.assertEqual(result, compute_weights(matrix, ["a", "b"], list("abcd"), config))
        self.assertEqual(result["weight_adjustments"][0]["action"], "drop_correlated")
        self.assertEqual(result["weights"], [1.0])
        # Exactly independent Bernoulli marginals: p=0.5 and p=0.01.
        scores = [[a, b] for a in [0, 1] for b in [0] * 99 + [1]]
        ids = [str(i) for i in range(len(scores))]
        old = compute_weights(scores, ["common", "rare"], ids, WeightingConfig(ridge=0))
        np.testing.assert_allclose(old["weights"], [0.166, 0.834], atol=0.001)
        new = compute_weights(scores, ["common", "rare"], ids,
            WeightingConfig(covariance_shrinkage=0.1, max_weight=0.6))
        np.testing.assert_allclose(new["weights"], [0.4, 0.6], atol=1e-8)
        self.assertEqual(new["weight_adjustments"][-1]["action"], "weight_cap")

    def test_new_construction_preserves_coverage_and_score_identity(self):
        """The new options build a finite fixture bank and retain an auditable input matrix."""
        config = self.config.model_copy(update={"min_discrimination": 0.1,
            "drop_covered_parent": True, "corrected_set_evaluators": True,
            "weighting": WeightingConfig(covariance_shrinkage=0.1, negative_weight_rule="drop_correlated")})
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            bank = construct_bank(self.dataset, self.policy, self.taxonomy, config, ScriptedService(), output)
            matrix, weights = read_json(output / "score_matrix.json"), read_json(output / "weights.json")
            self.assertEqual(weights["score_hash"], digest({k: matrix[k] for k in ("scores", "rubric_ids", "sample_ids")}))
            self.assertEqual(set(r.target_field for r in bank.rubrics), set(config.required_targets))
            self.assertIn("weight_adjustments", read_json(output / "construction_manifest.json"))

    def test_build_resume_and_tampering(self):
        """Fixture construction retains provenance, finite weights and tamper-evident artifacts."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            service = ScriptedService()
            bank = construct_bank(self.dataset, self.policy, self.taxonomy, self.config, service, output)
            self.assertEqual(bank.rubric_source, "rrd")
            self.assertTrue(bank.is_fixture)
            self.assertEqual(len(bank.rubrics), 3)
            self.assertAlmostEqual(sum(r.weight for r in bank.rubrics), 1)
            self.assertTrue(any(call["stage"] == "decompose" for call in service.calls))
            resumed = construct_bank(self.dataset, self.policy, self.taxonomy, self.config,
                                     ScriptedService(), output, resume=True)
            self.assertEqual(bank.content_hash, resumed.content_hash)
            (output / "weights.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                construct_bank(self.dataset, self.policy, self.taxonomy, self.config,
                               ScriptedService(), output, resume=True)

    def test_stage_limits_reach_decoding_and_empty_children_remain_valid(self):
        """Initial and child batches have distinct limits; empty decompositions still complete."""
        service = ScriptedService()
        config = self.config.model_copy(update={"initial_candidates": 3, "max_children": 2})
        with tempfile.TemporaryDirectory() as directory:
            bank = construct_bank(self.dataset, self.policy, self.taxonomy, config, service, Path(directory))
        self.assertEqual(len(bank.rubrics), 3)
        batches = [(stage, schema["properties"]["candidates"])
                   for stage, schema in service.schemas if stage in {"propose", "decompose"}]
        self.assertEqual({stage for stage, _ in batches}, {"propose", "decompose"})
        for stage, candidates in batches:
            self.assertEqual(candidates["maxItems"], 3 if stage == "propose" else 2)
            self.assertEqual(candidates.get("minItems", 0), 0)

    def test_oversized_batches_still_fail_without_truncation_or_retry(self):
        """Even a server ignoring either bound cannot bypass the local count guard."""
        for stage in ("propose", "decompose"):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as directory:
                service = ScriptedService(over_limit_stage=stage)
                output = Path(directory)
                with self.assertRaisesRegex(ValueError, "model exceeded proposal batch limit"):
                    construct_bank(self.dataset, self.policy, self.taxonomy, self.config, service, output)
                self.assertEqual(sum(call["stage"] == stage for call in service.calls), 1)
                self.assertEqual(read_json(output / "progress.json")["status"], "failed")
                self.assertFalse((output / "construction_manifest.json").exists())

    def test_leakage_and_failed_calls(self):
        """Construction family leakage and malformed service output cannot create a bank."""
        excluded = [self.dataset.samples[0].query.model_copy(update={"query_id": "other", "split": "train"})]
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "leakage"):
                construct_bank(self.dataset, self.policy, self.taxonomy, self.config,
                               ScriptedService(), Path(directory), excluded)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                construct_bank(self.dataset, self.policy, self.taxonomy, self.config,
                               ScriptedService(malformed=True), Path(directory))
            self.assertFalse((Path(directory) / "rubric_bank.json").exists())
            self.assertEqual(read_json(Path(directory) / "progress.json")["status"], "failed")

    def test_call_budget_and_coverage(self):
        """Hard budgets and absent policy coverage fail visibly rather than fabricating criteria."""
        for config in (self.config.model_copy(update={"max_calls": 1}),
                       self.config.model_copy(update={"require_all_categories": True})):
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaises((RuntimeError, ValueError)):
                    construct_bank(self.dataset, self.policy, self.taxonomy, config,
                                   ScriptedService(), Path(directory))
                self.assertFalse((Path(directory) / "rubric_bank.json").exists())

    def test_server_preflight(self):
        """Unfilled and insecure service settings are rejected without allocating a model."""
        with self.assertRaisesRegex(ValueError, "Fill before"):
            ServiceConfig(model="model", revision="TBU").validate_ready()
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            ServiceConfig(model="model", revision="a" * 40, base_url="http://remote.example/v1").validate_ready()

    def test_missing_categories_fail_before_model_calls(self):
        """Keep the coverage requirement and failure artifacts without paying for doomed proposals."""
        service = ScriptedService()
        config = self.config.model_copy(update={"require_all_categories": True})
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            with self.assertRaisesRegex(ValueError, "reference categories=.*fixture_risk"):
                construct_bank(self.dataset, self.policy, self.taxonomy, config, service, output)
            self.assertEqual(service.calls, [])
            progress = read_json(output / "progress.json")
            self.assertEqual((progress["status"], progress["calls"]), ("failed", 0))
            self.assertTrue((output / "construction_lock.json").is_file())
            self.assertTrue((output / "construction_input.json").is_file())
            self.assertFalse((output / "construction_manifest.json").exists())
            self.assertFalse((output / "rubric_bank.json").exists())
