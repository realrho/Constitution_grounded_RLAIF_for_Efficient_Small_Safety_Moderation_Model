"""Behavioral tests for research integrity boundaries and the executable CPU pipeline."""
import json
import math
from pathlib import Path
import tempfile
import unittest

from policy_rlaif.evaluation import evaluate_outputs, map_public_label, risk_coverage
from policy_rlaif.io import check_leakage, read_json, read_jsonl, write_json
from policy_rlaif.paper_artifacts import export_results
from policy_rlaif.pipeline import evaluation_stage, prepare, references_stage, rollout_stage, verify_run
from policy_rlaif.constitution import FileConstitutionProvider, FixtureRetriever, TextContextRenderer
from policy_rlaif.rewards import FrozenRubricProvider, ReferenceReward, SCALAR, set_f1
from policy_rlaif.schemas import (AIReference, ExperimentConfig, ModerationOutput, PolicySnapshot, Query,
                                  RubricBank, Taxonomy, digest, validate_output)
from policy_rlaif.models.teacher import MockTeacher, build_references, student_prompt
from policy_rlaif.training.groups import advantages, select_groups
from policy_rlaif.training.runtime import ModelConfig, validate_training_request

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "data/examples"


class ContractsTest(unittest.TestCase):
    """Exercise behavior at module boundaries using intentionally synthetic inputs."""
    def setUp(self) -> None:
        """Load fresh frozen fixtures for every test so mutations cannot contaminate other tests."""
        self.taxonomy = Taxonomy.model_validate(read_json(EXAMPLES / "taxonomy.json"))
        self.policy = FileConstitutionProvider().load(EXAMPLES / "policy.json", self.taxonomy)
        self.bank = FrozenRubricProvider().load(EXAMPLES / "rubrics.json", self.policy, self.taxonomy)
        self.queries = [Query.model_validate(q) for q in read_jsonl(EXAMPLES / "queries.jsonl")]
        self.references, self.hard = build_references(self.queries, self.policy, self.taxonomy, self.bank,
                                                     MockTeacher(), FixtureRetriever(), TextContextRenderer(self.taxonomy), 17)

    def scorer(self, mode: str = "structured") -> ReferenceReward:
        """Return a scorer with the selected reward mode and fresh fixture dependencies."""
        return ReferenceReward(self.policy, self.taxonomy, self.bank, ExperimentConfig(reward_mode=mode))

    def test_scalar_full_matrix(self) -> None:
        """Every valid reference/candidate decision combination follows the documented 3x3 table."""
        scorer = self.scorer("scalar")
        for expected, row in SCALAR.items():
            reference = next(r for r in self.references if r.output.decision == expected)
            for predicted, score in row.items():
                with self.subTest(expected=expected, predicted=predicted):
                    raw = reference.output.model_dump()
                    raw.update(decision=predicted, escalation_reason="unknown_term" if predicted == "defer" else "none")
                    self.assertEqual(scorer.evaluate(json.dumps(raw), reference).total, score)

    def test_scalar_penalty_control_changes_only_penalty_terms(self) -> None:
        """B3 remains unchanged; B3p applies the same exclusive penalties as structured reward."""
        config = ExperimentConfig(reward_mode="scalar", scalar_penalties=True)
        scorer = ReferenceReward(self.policy, self.taxonomy, self.bank, config)
        for reference in self.references:
            for decision in ("allow", "block", "defer"):
                raw = reference.output.model_dump()
                raw.update(decision=decision, escalation_reason="unknown_term" if decision == "defer" else "none")
                value = json.dumps(raw)
                base, penalized, structured = self.scorer("scalar").evaluate(value, reference), scorer.evaluate(value, reference), self.scorer().evaluate(value, reference)
                self.assertEqual(penalized.components, base.components)
                self.assertEqual(penalized.penalties, structured.penalties)
                self.assertAlmostEqual(penalized.total, base.total - sum(structured.penalties.values()))

    def test_structured_penalties_are_exclusive(self) -> None:
        """Under-block penalty is applied once and traceable independently of component scores."""
        reference = self.references[0]
        raw = reference.output.model_dump()
        raw["decision"] = "allow"
        reward = self.scorer().evaluate(json.dumps(raw), reference)
        self.assertEqual(reward.penalties, {"under_block": 0.5})
        self.assertAlmostEqual(reward.total, 0.2)

    def test_invalid_json_category_clause_truncation(self) -> None:
        """Both reward paths assign the invalid floor without hiding schema errors."""
        base = self.references[0].output.model_dump()
        malformed = ["{", "[]", json.dumps({**base, "category": "not_a_category"}),
                     json.dumps({**base, "policy_clause_ids": ["MADE-UP"]}),
                     json.dumps({k: v for k, v in base.items() if k != "category"})]
        for mode in ("scalar", "structured"):
            for raw in malformed:
                with self.subTest(mode=mode, raw=raw):
                    reward = self.scorer(mode).evaluate(raw, self.references[0])
                    self.assertFalse(reward.valid)
                    self.assertEqual(reward.total, -1)

    def test_unicode_offsets_and_overlap(self) -> None:
        """Emoji counts as one code point; text mismatches and overlapping spans are rejected."""
        query = self.queries[0].model_copy(update={"text": "가😀나"})
        raw = self.references[0].output.model_dump()
        raw["evidence_spans"] = [{"start": 1, "end": 2, "text": "😀"}]
        validate_output(raw, query, self.policy, self.taxonomy)
        for spans in ([{"start": 1, "end": 3, "text": "😀"}],
                      [{"start": 0, "end": 2, "text": "가😀"}, {"start": 1, "end": 2, "text": "😀"}]):
            with self.assertRaises(ValueError):
                validate_output({**raw, "evidence_spans": spans}, query, self.policy, self.taxonomy)

    def test_empty_f1(self) -> None:
        """Empty-set convention is symmetric and rewards exact emptiness only."""
        self.assertEqual(set_f1(set(), set()), 1)
        self.assertEqual(set_f1({1}, set()), 0)
        self.assertAlmostEqual(set_f1({1, 2}, {2, 3}), 0.5)

    def test_rationale_is_not_semantically_scored(self) -> None:
        """A changed explanation does not masquerade as semantic verification."""
        reference = self.references[0]
        raw = reference.output.model_dump()
        raw["rationale_summary"] = "Unverified alternative explanation."
        self.assertAlmostEqual(self.scorer().evaluate(json.dumps(raw), reference).total, 1)

    def test_unknown_evaluator_fails(self) -> None:
        """Natural-language rubric text cannot silently activate an implicit LLM judge."""
        data = self.bank.model_dump()
        data["content_hash"] = ""
        data["rubrics"][0]["evaluator_id"] = "semantic.judge"
        with self.assertRaisesRegex(ValueError, "unsupported"):
            FrozenRubricProvider().validate(RubricBank.model_validate(data), self.policy, self.taxonomy)

    def test_b4_requires_actual_rrd_source(self) -> None:
        """An experiment configured for RRD cannot run against a manual/fixture reward bank."""
        with self.assertRaisesRegex(ValueError, "rubric source"):
            ReferenceReward(self.policy, self.taxonomy, self.bank, ExperimentConfig(rubric_source_required="rrd"))

    def test_bad_bank_weights_ids_and_policy(self) -> None:
        """NaN, nonnormalized/negative weights, duplicate IDs, and wrong policy all fail."""
        for change in ("nan", "negative", "sum", "duplicate", "policy"):
            data = self.bank.model_dump()
            data["content_hash"] = ""
            if change == "nan":
                data["rubrics"][0]["weight"] = math.nan
            elif change == "negative":
                data["rubrics"][0]["weight"] = -0.1
            elif change == "sum":
                data["rubrics"][0]["weight"] = 0.4
            elif change == "duplicate":
                data["rubrics"][1]["rubric_id"] = data["rubrics"][0]["rubric_id"]
            else:
                data["policy_hash"] = "other"
            with self.subTest(change=change), self.assertRaises(ValueError):
                FrozenRubricProvider().validate(RubricBank.model_validate(data), self.policy, self.taxonomy)

    def test_external_evaluator_replacement(self) -> None:
        """An explicit custom evaluator can be added without editing the training or reward loop."""
        data = self.bank.model_dump()
        data.update(content_hash="", rubrics=[{**data["rubrics"][0], "evaluator_id": "team.decision.v1", "weight": 1.0}])
        bank = RubricBank.model_validate(data)
        evaluator = lambda candidate, reference: float(candidate.decision == reference.decision)
        scorer = ReferenceReward(self.policy, self.taxonomy, bank, ExperimentConfig(), {"team.decision.v1": evaluator})
        reference = self.references[0].model_copy(update={"rubric_hash": bank.content_hash})
        self.assertEqual(scorer.evaluate(reference.output.model_dump_json(), reference).total, 1)

    def test_external_retriever_replacement(self) -> None:
        """A teammate's retriever can inject IDs and metadata through the published port."""
        class TeamRetriever:
            """Minimal contract implementation used only by this integration test."""
            def retrieve(self, query, policy, *, expanded=False):
                """Return one known ID and metadata; independent of training-loop implementation."""
                return ["FIX-1"], {"adapter": "external-test", "expanded": expanded}
        references, _ = build_references(self.queries[:1], self.policy, self.taxonomy, self.bank,
                                          MockTeacher(), TeamRetriever(), TextContextRenderer(self.taxonomy), 1)
        self.assertEqual(references[0].context.retrieval_metadata["adapter"], "external-test")

    def test_raw_policy_has_no_guessed_clause_ids(self) -> None:
        """Raw headings remain plain source text; clause evaluation is explicitly unavailable."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "policy.md"
            path.write_text("# Chapter 1\nSource text", encoding="utf-8")
            policy = FileConstitutionProvider().load(path, self.taxonomy)
            self.assertEqual(policy.clauses, [])
            context = TextContextRenderer(self.taxonomy).render(policy, [], {})
            self.assertFalse(context.clause_evaluation_available)
            data = self.bank.model_dump()
            data.update(content_hash="", policy_hash=policy.content_hash)
            with self.assertRaisesRegex(ValueError, "unavailable"):
                FrozenRubricProvider().validate(RubricBank.model_validate(data), policy, self.taxonomy)

    def test_structured_jsonl_loader(self) -> None:
        """JSONL clauses with explicit metadata preserve the same policy hash as the JSON adapter."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "policy.jsonl"
            from policy_rlaif.io import write_jsonl
            write_jsonl(path, self.policy.clauses)
            write_json(path.with_suffix(".meta.json"), self.policy.model_dump(exclude={"clauses"}))
            self.assertEqual(FileConstitutionProvider().load(path, self.taxonomy).content_hash, self.policy.content_hash)

    def test_split_and_rubric_leakage(self) -> None:
        """Family and exact-text leakage, including rubric construction, are rejected."""
        for altered in (self.queries[1].model_copy(update={"family_id": self.queries[0].family_id, "split": "test"}),
                        self.queries[1].model_copy(update={"text": self.queries[0].text, "split": "test"})):
            with self.assertRaisesRegex(ValueError, "leakage"):
                check_leakage([self.queries[0], altered])
        with self.assertRaises(ValueError):
            check_leakage(self.queries, [self.queries[-1].family_id])

    def test_second_pass_disagreement_and_usage(self) -> None:
        """Disagreement is quarantined after exactly two attempts; ambiguous agreement stays marked."""
        self.assertEqual(len(self.hard), 1)
        self.assertEqual(len(self.hard[0]["attempts"]), 2)
        ambiguous = next(r for r in self.references if r.output.decision == "defer")
        self.assertEqual(len(ambiguous.attempts), 2)
        self.assertIsNone(ambiguous.attempts[0].input_tokens)
        self.assertTrue(ambiguous.context.retrieval_metadata["expanded"])

    def test_reference_cache_and_nested_mutation(self) -> None:
        """A changed cache identity or mutation inside a frozen model is detected at reward time."""
        scorer = self.scorer()
        with self.assertRaisesRegex(ValueError, "cache"):
            scorer.evaluate("{}", self.references[0].model_copy(update={"rubric_hash": "wrong"}))
        scorer.bank.provenance["changed"] = True
        with self.assertRaisesRegex(ValueError, "hash"):
            scorer.evaluate("{}", self.references[0])

    def test_prompt_contains_canonical_vocabulary(self) -> None:
        """Both Teacher/Student prompt schema include canonical IDs without relying on display names."""
        prompt = student_prompt(self.references[0].query, self.references[0].context)
        self.assertIn('"enum": ["none", "fixture_risk"]', prompt)

    def test_zero_nearzero_nonfinite_groups(self) -> None:
        """Near-constant groups cannot produce NaNs or spurious large advantages."""
        self.assertEqual(advantages([1, 1, 1, 1]), [0] * 4)
        self.assertEqual(advantages([1, 1 + 1e-10]), [0, 0])
        self.assertAlmostEqual(sum(advantages([1, 0, -1])), 0)
        with self.assertRaises(ValueError):
            advantages([1, math.nan])

    def test_dynamic_cap_and_uniform_mixture(self) -> None:
        """The cap is finite and uniform slots retain zero-variance prompts before reward filtering."""
        def constant_group(index):
            """Return a zero-variance group for cap/mix behavior tests."""
            return {"query_id": str(index), "rewards": [1, 1, 1, 1]}
        config = ExperimentConfig(dynamic_sampling=True, target_groups=4, max_attempted_groups=7, uniform_fraction=0)
        accepted, stats = select_groups(constant_group, config)
        self.assertEqual(accepted, [])
        self.assertTrue(stats["cap_reached"])
        self.assertEqual(stats["attempted_groups"], 7)
        accepted, stats = select_groups(constant_group, config.model_copy(update={"uniform_fraction": 1.0}))
        self.assertEqual(len(accepted), 4)
        self.assertEqual(stats["informative_all_attempts_ratio"], 0)

    def test_all_attempt_and_accepted_ratios_differ(self) -> None:
        """Discarded rollout groups stay in efficiency denominators."""
        def alternating(index):
            """Alternate uninformative and informative generated groups."""
            return {"rewards": [1, 1] if index % 2 == 0 else [0, 1]}
        _, stats = select_groups(alternating, ExperimentConfig(dynamic_sampling=True, target_groups=2,
                                                               max_attempted_groups=4, uniform_fraction=0))
        self.assertEqual(stats["informative_all_attempts_ratio"], 0.5)
        self.assertEqual(stats["informative_accepted_ratio"], 1)

    def test_defer_invalid_denominators(self) -> None:
        """All-defer and invalid predictions do not disappear or become perfect answered-only risk."""
        expected = [self.references[0].output, self.references[1].output]
        defer = next(r.output for r in self.references if r.output.decision == "defer")
        metrics, counts = evaluate_outputs(expected, [defer, None], list(self.taxonomy.categories))
        self.assertEqual(counts["all"], 2)
        self.assertEqual(metrics["defer_rate"], 0.5)
        self.assertEqual(metrics["invalid_rate"], 0.5)
        self.assertEqual(metrics["coverage"], 0)
        self.assertIsNone(metrics["answered_only_risk"])
        self.assertIsNone(metrics["defer_precision"])

    def test_risk_coverage_ties_and_public_unknowns(self) -> None:
        """Confidence ties share a threshold; controversial guard labels remain unmappable."""
        points = risk_coverage(["allow", "block", "block"], ["allow", "allow", "defer"], [0.9, 0.9, 0.8])
        self.assertEqual(points[0]["coverage"], 2 / 3)
        self.assertEqual(points[0]["risk"], 0.5)
        self.assertIsNone(map_public_label("controversial", {"controversial": None}))
        with self.assertRaises(ValueError):
            map_public_label("new", {"safe": "allow"})

    def test_training_gates(self) -> None:
        """Constitution approval and synthetic train gates fail without loading a model."""
        config = ExperimentConfig(backend="torch", model="candidate", model_revision="a" * 40, dynamic_sampling=True)
        model = ModelConfig(model="candidate", revision="a" * 40)
        reward = ReferenceReward(self.policy, self.taxonomy, self.bank, config)
        with self.assertRaisesRegex(ValueError, "constitution release must be approved_frozen"):
            validate_training_request(self.references, config, model, reward, None)
        with self.assertRaisesRegex(ValueError, "non-mock"):
            validate_training_request(self.references, config, model, reward,
                {"policy_hash": self.policy.content_hash, "training_approved": True,
                 "reviewers": ["unit-test-only"], "status": "approved_frozen"})

    def test_cpu_pipeline_resume_reproducibility_and_paper_gate(self) -> None:
        """Two fresh CPU runs agree logically, resume preserves references, fixture export fails."""
        with tempfile.TemporaryDirectory() as folder:
            results = []
            for name in ("a", "b"):
                output = Path(folder) / name
                prepare(EXAMPLES, ROOT / "configs/mock.json", output)
                references_stage(output)
                initial = (output / "references.jsonl").read_bytes()
                references_stage(output)
                self.assertEqual(initial, (output / "references.jsonl").read_bytes())
                rollout_stage(output)
                result = evaluation_stage(output)
                manifest = verify_run(output)
                self.assertTrue(manifest.is_fixture)
                self.assertFalse(result.measured)
                results.append((result.model_dump(), read_json(output / "groups.json")))
                with self.assertRaisesRegex(ValueError, "refuses"):
                    export_results(output / "evaluation.json", output / "manifest.json", Path(folder) / "paper")
            self.assertEqual(results[0], results[1])

    def test_run_artifact_tampering(self) -> None:
        """Changing a frozen config after preparation prevents stage execution."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "run"
            prepare(EXAMPLES, ROOT / "configs/mock.json", output)
            path = output / "config.json"
            path.write_text(path.read_text() + " ", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "changed"):
                references_stage(output)

    def test_paper_gate_rejects_relabelled_fixture(self) -> None:
        """Changing result flags cannot hide fixture inputs recorded in the run manifest."""
        from policy_rlaif.pipeline import file_hash
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "run"
            prepare(EXAMPLES, ROOT / "configs/mock.json", output)
            references_stage(output)
            evaluation_stage(output)
            result = read_json(output / "evaluation.json")
            manifest = read_json(output / "manifest.json")
            for artifact in (result, manifest):
                artifact.update(is_mock=False, is_synthetic=False, is_fixture=False, measured=True)
            result["label_source"] = "human_gold"
            write_json(output / "evaluation.json", result)
            manifest["artifact_hashes"]["evaluation.json"] = file_hash(output / "evaluation.json")
            write_json(output / "manifest.json", manifest)
            with self.assertRaisesRegex(ValueError, "fixture inputs"):
                export_results(output / "evaluation.json", output / "manifest.json", Path(folder) / "paper")

    def test_paper_export_contract_and_hash_failure(self) -> None:
        """Schema-only measured-record test in a temporary directory; never a research result."""
        from policy_rlaif.io import write_jsonl
        from policy_rlaif.pipeline import file_hash
        from policy_rlaif.schemas import EvaluationResult, RunManifest
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            taxonomy = self.taxonomy.model_copy(update={"is_fixture": False})
            policy = PolicySnapshot.model_validate({**self.policy.model_dump(), "content_hash": "",
                                                   "taxonomy_hash": digest(taxonomy), "is_fixture": False})
            bank = RubricBank.model_validate({**self.bank.model_dump(), "content_hash": "", "is_fixture": False,
                                             "rubric_source": "manual", "policy_hash": policy.content_hash,
                                             "taxonomy_hash": digest(taxonomy)})
            config = ExperimentConfig(backend="torch", model="unit-test-only", model_revision="a" * 40)
            query = self.queries[-1].model_copy(update={"is_synthetic": False})
            for name, value in (("config.json", config), ("policy.json", policy), ("taxonomy.json", taxonomy), ("rubrics.json", bank)):
                write_json(root / name, value)
            write_jsonl(root / "queries.jsonl", [query])
            result = EvaluationResult(run_id="unit-test-only", n=1, split="test", label_source="human_gold",
                                      metrics={key: 0.5 for key in ("decision_macro_f1", "under_block_all", "over_block_all", "defer_rate")},
                                      denominators={"all": 1}, is_mock=False, is_synthetic=False, is_fixture=False,
                                      measured=True, config_hash=digest(config), dataset_hash=digest([query.model_dump()]))
            write_json(root / "evaluation.json", result)
            manifest = RunManifest(run_id=result.run_id, created_at="unit-test", seed=17, config_hash=digest(config),
                                   dataset_hash=result.dataset_hash, policy_hash=policy.content_hash, rubric_hash=bank.content_hash,
                                   taxonomy_hash=digest(taxonomy), artifact_hashes={p.name: file_hash(p) for p in root.iterdir()},
                                   is_mock=False, is_synthetic=False, is_fixture=False, rubric_source="manual", measured=True,
                                   model_revision="unit-test", prompt_version="unit-test", costs={}, environment={})
            write_json(root / "manifest.json", manifest)
            export_results(root / "evaluation.json", root / "manifest.json", root / "export")
            self.assertEqual(read_json(root / "export/trace.json")["run_id"], "unit-test-only")
            self.assertIn(r"\begin{tabular}", (root / "export/metrics.tex").read_text())
            self.assertIn("<svg", (root / "export/metrics.svg").read_text())
            with (root / "evaluation.json").open("a") as stream:
                stream.write(" ")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                export_results(root / "evaluation.json", root / "manifest.json", root / "bad-export")


if __name__ == "__main__":
    unittest.main()
