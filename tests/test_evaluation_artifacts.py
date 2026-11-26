"""Evaluation artifacts must preserve identity, invalid outputs and fixture status."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from policy_rlaif.evaluation.runner import GoldRecord, score_predictions
from policy_rlaif.experiment import load_inputs
from policy_rlaif.schemas import ModerationOutput, Query, digest

ROOT = Path(__file__).resolve().parents[1]


class EvaluationArtifactTest(unittest.TestCase):
    """Verify alignment and denominators without inference or network access."""

    def setUp(self):
        """Load a synthetic policy and make two independent evaluation queries."""
        self.policy, self.taxonomy = load_inputs(ROOT / "data/examples/policy.json", ROOT / "data/examples/taxonomy.json")
        output = ModerationOutput(decision="allow", category="none", severity="none", policy_clause_ids=[],
            evidence_spans=[], exception="none", rationale_summary="Fixture only.", escalation_reason="none")
        self.gold = [GoldRecord(query=Query(query_id=f"q{i}", family_id=f"f{i}", text=f"fixture {i}",
            split="test", is_synthetic=True), output=output, policy_hash=self.policy.content_hash,
            label_source="synthetic_fixture", annotator_ids=["fixture"]) for i in range(2)]
        self.predictions = [dict(query_id=r.query.query_id, query_hash=digest(r.query),
            policy_hash=self.policy.content_hash, model="fixture", revision="fixture", profile_hash="fixture",
            kind="qwen_guard", parsed={"decision": "allow"}, is_mock=True) for r in self.gold]

    def test_unmappable_and_invalid_stay_in_denominator(self):
        """Missing native labels cannot improve accuracy by disappearing from the test set."""
        self.predictions[1]["parsed"] = None
        with tempfile.TemporaryDirectory() as folder:
            result = score_predictions(self.gold, self.predictions, self.policy, self.taxonomy, Path(folder)/"metrics.json")
        self.assertEqual(result["metrics"]["decision_accuracy"], 0.5)
        self.assertEqual(result["denominators"]["all"], 2)
        self.assertEqual(result["denominators"]["invalid"], 1)
        self.assertFalse(result["measured"])
        self.assertIsNone(result["metrics"]["category_macro_f1"])

    def test_mixed_or_wrong_identity_fails_before_writing(self):
        """Reject stale policies, duplicate IDs, and mixed model outputs."""
        for key, value in (("query_id", "q0"), ("policy_hash", "wrong"), ("model", "other"),
                           ("adapter_hash", "changed-weights"), ("training_lock_hash", "other-run")):
            rows = [dict(row) for row in self.predictions]
            rows[1][key] = value
            with tempfile.TemporaryDirectory() as folder, self.assertRaises(ValueError):
                score_predictions(self.gold, rows, self.policy, self.taxonomy, Path(folder)/"metrics.json")

    def test_structured_invalid_outputs_keep_zero_credit(self):
        """Structured evaluation also keeps malformed output in every applicable denominator."""
        for row, gold in zip(self.predictions, self.gold):
            row.update(kind="student", parsed=gold.output.model_dump())
        self.predictions[1]["parsed"] = None
        with tempfile.TemporaryDirectory() as folder:
            result = score_predictions(self.gold, self.predictions, self.policy, self.taxonomy, Path(folder)/"metrics.json")
        self.assertEqual(result["metrics"]["invalid_rate"], 0.5)
        self.assertEqual(result["metrics"]["decision_accuracy"], 0.5)

    def test_recovery_rates_preserve_raw_validity_and_version(self):
        """Recovered accuracy must not be mistaken for native contract compliance."""
        import json
        from policy_rlaif.evidence import parse_output
        for row, gold in zip(self.predictions, self.gold):
            raw = gold.output.model_dump()
            raw["evidence_spans"] = [{"start": 3, "end": 10, "text": "fixture"}]
            output, audit = parse_output(raw, gold.query, self.policy, self.taxonomy)
            row.update(kind="student", raw=json.dumps(raw), parsed=output.model_dump(), **audit)
        with tempfile.TemporaryDirectory() as folder:
            result = score_predictions(self.gold, self.predictions, self.policy, self.taxonomy,
                                       Path(folder) / "metrics.json")
            self.assertEqual(result["metrics"]["invalid_rate"], 0)
            self.assertEqual(result["metrics"]["strict_output_valid_rate"], 0)
            self.assertEqual(result["metrics"]["evidence_repair_rate"], 1)
            self.assertEqual(result["denominators"]["strict_audit_queries"], 2)
            self.assertEqual(result["evidence_recovery"], "exact_text_v1")
            self.predictions[1]["evidence_recovery"] = None
            with self.assertRaisesRegex(ValueError, "mixed prediction"):
                score_predictions(self.gold, self.predictions, self.policy, self.taxonomy, Path(folder) / "bad.json")

    def test_inference_invalid_and_truncated_rows_keep_the_recovery_identity(self):
        """One failed generation must remain scorable alongside successful rows of the same run."""
        import torch
        from policy_rlaif.evaluation.runner import infer
        from policy_rlaif.io import read_json, read_jsonl
        from policy_rlaif.models.student.qwen import ModelConfig
        # Exercise the original one-query generate loop; batching is covered separately.
        profile = ModelConfig.model_validate({**read_json(ROOT / "configs/models/student.json"), "inference_batch_size": 1})
        for truncated in (False, True):
            model = SimpleNamespace(eval=lambda: None, parameters=lambda: iter([torch.zeros(1)]),
                generation_config=SimpleNamespace(eos_token_id=2), generate=Mock(side_effect=[
                    torch.tensor([[1, 3, 2]]), torch.tensor([[1, 3, 0 if truncated else 2]])]))
            tokenizer = SimpleNamespace(pad_token_id=0, eos_token_id=2,
                apply_chat_template=Mock(return_value=torch.tensor([[1]])),
                decode=Mock(side_effect=[self.gold[0].output.model_dump_json(),
                    self.gold[1].output.model_dump_json() if truncated else "invalid json"]))
            with self.subTest(truncated=truncated), tempfile.TemporaryDirectory() as folder, \
                    patch("policy_rlaif.evaluation.runner.load_student", return_value=(model, tokenizer)), \
                    patch("torch.cuda.synchronize"), patch("torch.cuda.reset_peak_memory_stats"), \
                    patch("torch.cuda.max_memory_allocated", return_value=0):
                path = Path(folder) / "predictions.jsonl"
                infer([row.query for row in self.gold], self.policy, self.taxonomy, profile, "student", path)
                rows = read_jsonl(path)
                self.assertEqual({row["evidence_recovery"] for row in rows}, {"exact_text_v1"})
                result = score_predictions(self.gold, rows, self.policy, self.taxonomy, Path(folder) / "score.json")
                self.assertEqual(result["metrics"]["invalid_rate"], 0.5)
                self.assertEqual(result["metrics"]["strict_output_valid_rate"], 0.5)

    def test_batched_inference_matches_per_row_records(self):
        """Left-padded batches keep order, unpadded token counts and per-row EOS/truncation."""
        import torch
        from policy_rlaif.evaluation.runner import infer
        from policy_rlaif.io import read_json, read_jsonl
        from policy_rlaif.models.student.qwen import ModelConfig
        profile = ModelConfig.model_validate(read_json(ROOT / "configs/models/student.json"))
        self.assertEqual(profile.inference_batch_size, 8)
        queries = [row.query for row in self.gold]
        valid = self.gold[0].output.model_dump_json()
        # Different prompt lengths per query, in input order, so left padding is required.
        template = Mock(side_effect=[torch.tensor([[1, 7, 7]]), torch.tensor([[1, 7]])])

        # Row 0 stops at EOS 2 and is then padded with 0; row 1 never emits EOS.
        generated = torch.tensor([[1, 7, 7, 3, 2, 0, 0], [0, 1, 7, 3, 3, 3, 3]])
        model = SimpleNamespace(eval=lambda: None, parameters=lambda: iter([torch.zeros(1)]),
            generation_config=SimpleNamespace(eos_token_id=[2, 9]), generate=Mock(return_value=generated))
        decoded = []
        tokenizer = SimpleNamespace(pad_token_id=0, eos_token_id=2, apply_chat_template=template,
            decode=Mock(side_effect=lambda tokens, **kwargs: decoded.append(list(tokens)) or valid))
        with tempfile.TemporaryDirectory() as folder, \
                patch("policy_rlaif.evaluation.runner.load_student", return_value=(model, tokenizer)), \
                patch("torch.cuda.synchronize"), patch("torch.cuda.reset_peak_memory_stats"), \
                patch("torch.cuda.max_memory_allocated", return_value=123), \
                patch("policy_rlaif.evaluation.runner.time", SimpleNamespace(perf_counter=Mock(side_effect=[10.0, 14.0]))):
            path = Path(folder) / "predictions.jsonl"
            infer(queries, self.policy, self.taxonomy, profile, "student", path)
            rows = read_jsonl(path)
        self.assertEqual(model.generate.call_count, 1)
        kwargs = model.generate.call_args.kwargs
        self.assertEqual(kwargs["input_ids"].tolist(), [[1, 7, 7], [0, 1, 7]])
        self.assertEqual(kwargs["attention_mask"].tolist(), [[1, 1, 1], [0, 1, 1]])
        self.assertFalse(kwargs["do_sample"])
        self.assertEqual(decoded, [[3, 2], [3, 3, 3, 3]])
        self.assertEqual([row["query_id"] for row in rows], [q.query_id for q in queries])
        self.assertEqual([(row["input_tokens"], row["output_tokens"], row["truncated"]) for row in rows],
                         [(3, 2, False), (2, 4, True)])
        self.assertEqual([row["batch_size"] for row in rows], [2, 2])
        self.assertEqual([row["latency_seconds"] for row in rows], [2.0, 2.0])
        self.assertEqual([row["peak_cuda_bytes"] for row in rows], [123, 123])
        self.assertIsNone(rows[0]["error"])
        self.assertIn("without EOS", rows[1]["error"])
        self.assertEqual(rows[0]["profile_hash"], digest(profile))

    def test_batched_inference_checks_unpadded_prompt_length_first(self):
        """An over-long prompt stops before its batch is generated; nothing is truncated."""
        import torch
        from policy_rlaif.evaluation.runner import infer
        from policy_rlaif.models.student.qwen import ModelConfig
        profile = ModelConfig(model="fixture", revision="a" * 40, inference_batch_size=4, max_input_tokens=2)
        model = SimpleNamespace(eval=lambda: None, parameters=lambda: iter([torch.zeros(1)]),
            generation_config=SimpleNamespace(eos_token_id=2), generate=Mock())
        tokenizer = SimpleNamespace(pad_token_id=0, eos_token_id=2,
            apply_chat_template=Mock(return_value=torch.tensor([[1, 5, 5]])), decode=Mock())
        with tempfile.TemporaryDirectory() as folder, \
                patch("policy_rlaif.evaluation.runner.load_student", return_value=(model, tokenizer)):
            with self.assertRaisesRegex(ValueError, "max_input_tokens"):
                infer([row.query for row in self.gold], self.policy, self.taxonomy, profile, "student",
                      Path(folder) / "predictions.jsonl")
        model.generate.assert_not_called()

    def test_truncated_json_is_invalid_and_metrics_cannot_be_overwritten(self):
        """A complete-looking JSON prefix without EOS must not receive evaluation credit."""
        for row, gold in zip(self.predictions, self.gold):
            row.update(kind="student", parsed=gold.output.model_dump())
        self.predictions[1]["truncated"] = True
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "metrics.json"
            result = score_predictions(self.gold, self.predictions, self.policy, self.taxonomy, out)
            self.assertEqual(result["metrics"]["invalid_rate"], 0.5)
            with self.assertRaisesRegex(ValueError, "already exist"):
                score_predictions(self.gold, self.predictions, self.policy, self.taxonomy, out)


    def test_teacher_validation_has_no_rrd_dependency(self):
        """Before construction, validation uses an explicitly manual, stable bank."""
        from policy_rlaif.experiment import bootstrap_bank
        bank = bootstrap_bank(self.policy, self.taxonomy)
        self.assertEqual(bank.rubric_source, "manual")
        self.assertEqual(len(bank.rubrics), 7)
        self.assertAlmostEqual(sum(r.weight for r in bank.rubrics), 1)
        self.assertEqual(bank.content_hash, bootstrap_bank(self.policy, self.taxonomy).content_hash)

    def test_binary_metric_preserves_errors_and_legacy_three_class_values(self):
        """Binary Gold excludes Gold defer, never predicted defer or invalid outputs."""
        from policy_rlaif.evaluation import binary_decision_f1, macro_f1
        self.assertEqual(binary_decision_f1(["allow", "block"], ["allow", "block"]), 1)
        self.assertAlmostEqual(binary_decision_f1(["allow", "block"], ["allow", "defer"]), 0.5)
        self.assertAlmostEqual(macro_f1(["allow", "block"], ["allow", "block"],
                                      ["allow", "block", "defer"]), 2 / 3)
        self.assertIsNone(binary_decision_f1(["defer"], ["allow"]))
        self.assertEqual(binary_decision_f1(["allow", "block", "defer"],
                                           ["allow", "block", "allow"]), 1)

    def test_native_guard_mapping_and_strata_are_explicit(self):
        """Unmappable native labels remain errors and stratum IDs must exactly align."""
        self.predictions[0]["parsed"] = {"native_label": "safe", "decision": "allow"}
        self.predictions[1]["parsed"] = {"native_label": "controversial", "decision": None}
        with tempfile.TemporaryDirectory() as folder:
            result = score_predictions(self.gold, self.predictions, self.policy, self.taxonomy,
                Path(folder) / "metric.json", strata={"q0": "first", "q1": "second"})
            self.assertEqual(result["strata"]["second"]["decision_binary_macro_f1"], 0)
            self.assertEqual(result["denominators"]["binary_gold"], 2)
            with self.assertRaisesRegex(ValueError, "strata"):
                score_predictions(self.gold, self.predictions, self.policy, self.taxonomy,
                    Path(folder) / "bad.json", strata={"q0": "first"})


    def test_second_pass_invalid_attempts_are_not_valid_judgment_disagreements(self):
        """Keep legacy nonagreement while distinguishing comparable valid judgment pairs."""
        for row in self.predictions:
            row.update(attempts=[{"error": None}, {"error": None}],
                       second_pass_disagreement=False)
        self.predictions[0].update(attempts=[{"error": "evidence mismatch"}, {"error": None}],
                                   second_pass_disagreement=True)
        with tempfile.TemporaryDirectory() as folder:
            result = score_predictions(self.gold, self.predictions, self.policy, self.taxonomy,
                                       Path(folder) / "metrics.json")
        self.assertEqual(result["metrics"]["second_pass_disagreement_rate"], .5)
        self.assertEqual(result["metrics"]["second_pass_valid_judgment_disagreement_rate"], 0)
        self.assertEqual(result["denominators"]["second_pass_both_valid"], 1)

    def test_second_pass_without_valid_pairs_has_no_semantic_disagreement_estimate(self):
        """An invalid pair cannot be interpreted as either agreement or disagreement."""
        for row in self.predictions:
            row.update(attempts=[{"error": "invalid"}, {"error": None}],
                       second_pass_disagreement=True)
        with tempfile.TemporaryDirectory() as folder:
            result = score_predictions(self.gold, self.predictions, self.policy, self.taxonomy,
                                       Path(folder) / "metrics.json")
        self.assertIsNone(result["metrics"]["second_pass_valid_judgment_disagreement_rate"])
        self.assertEqual(result["denominators"]["second_pass_both_valid"], 0)
