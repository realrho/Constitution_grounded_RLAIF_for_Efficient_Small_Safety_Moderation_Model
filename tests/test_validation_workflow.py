"""Verify shared development isolation and human Gold identity without model calls."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

from policy_rlaif.evaluation.gold import inspect_gold_release, require_final_protocol
from policy_rlaif.evaluation.runner import GoldRecord, score_predictions
from policy_rlaif.experiment import bootstrap_bank, load_inputs, load_queries, prepare_construction
from policy_rlaif.io import read_json, read_jsonl, write_json, write_jsonl
from policy_rlaif.models.teacher import build_references
from policy_rlaif.pipeline import file_hash
from policy_rlaif.schemas import ModerationOutput, Query, digest
from policy_rlaif.validation_split import eligible_singletons, lineage_keys, select_validation

ROOT = Path(__file__).resolve().parents[1]


class ValidationAllocationTests(unittest.TestCase):
    """Check the actual release and small controlled family counterexamples."""

    def test_preflight_does_not_require_teacher_approval_or_gold_for_smoke(self):
        """Pending annotations do not become an execution gate; policy review remains."""
        spec = importlib.util.spec_from_file_location("preflight", ROOT / "scripts/preflight.py")
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        report = module.inspect_settings(ROOT, "construction")
        self.assertFalse(any("gold" in issue.lower() or "qualification" in issue.lower() for issue in report["issues"]))
        self.assertTrue(any("policy bundle" in issue for issue in report["issues"]))
        self.assertNotIn("qualification", read_json(ROOT / "configs/environment.json"))
        self.assertFalse((ROOT / "configs/teacher_qualification.json").exists())

    def test_release_counts_identity_and_known_family_isolation(self):
        """All 56,000 inputs are accounted for; final strata and known families survive."""
        manifest = read_json(ROOT / "data/manifest.json")
        expected = {"train": 49000, "rubric": 1000, "validation": 1000, "test": 5000}
        ids, texts, owners, pairs = set(), set(), {}, {}
        for entry in manifest["splits"]:
            split = entry["split"]
            queries = load_queries(ROOT / entry["path"])
            origins = read_jsonl(ROOT / f"data/corpus/english_search_v2/{split}.provenance.jsonl")
            self.assertEqual(len(queries), expected[split])
            self.assertEqual(len(origins), len(queries))
            self.assertEqual(file_hash(ROOT / entry["path"]), entry["sha256"])
            for query, origin in zip(queries, origins):
                self.assertNotIn(query.query_id, ids)
                self.assertNotIn(query.text, texts)
                self.assertEqual(query.query_id, origin["query_id"])
                ids.add(query.query_id); texts.add(query.text)
                for key in lineage_keys(query.model_dump(), origin):
                    self.assertEqual(owners.setdefault(key, split), split)
            pairs[split] = [(q.model_dump(), p) for q, p in zip(queries, origins)]
        selection = read_json(ROOT / "data/corpus/english_search_v2/validation_selection.json")
        self.assertEqual(set(selection["selected_query_ids"]), {q["query_id"] for q, _ in pairs["validation"]})
        self.assertEqual(select_validation(pairs["train"] + pairs["validation"], set(selection["selected_query_ids"])), selection["selected_query_ids"])
        self.assertEqual(next(e for e in manifest["splits"] if e["split"] == "test")["strata"],
                         {"approve": 3000, "violation": 1000, "challenge": 1000})

    def test_related_families_and_lexical_variants_are_not_movable(self):
        """Known translations and high-overlap rewrites cannot leave a sibling behind."""
        rows = []
        for i, text in enumerate(("one two three four", "one two three four five", "translation a", "translation b", "unique subject")):
            query = {"query_id": str(i), "family_id": str(i), "text": text}
            origin = {"parent_query_id": str(i), "parent_text_sha256": str(i), "source": "unit-test",
                      "source_file": "fixture", "source_id": str(i)}
            if i in (2, 3):
                origin["source_family_hint"] = "same-original"
            rows.append((query, origin))
        self.assertEqual(eligible_singletons(rows), {"4"})
        self.assertEqual(eligible_singletons(rows, {"0", "4"}), {"4"})
        with self.assertRaisesRegex(ValueError, "insufficient"):
            select_validation([], set())

    def test_smoke_subset_contains_no_answers_and_preserves_long_inputs(self):
        """Sixteen original validation inputs cover all twelve source/style cells."""
        spec = importlib.util.spec_from_file_location("select_smoke_queries", ROOT / "scripts/select_smoke_queries.py")
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        queries = load_queries(ROOT / "data/queries/validation/queries.jsonl")
        origins = read_jsonl(ROOT / "data/corpus/english_search_v2/validation.provenance.jsonl")
        selected = module.select(queries, origins)
        self.assertEqual(len(selected), 16)
        self.assertEqual(max(len(q.text) for q in selected), max(len(q.text) for q in queries))
        self.assertTrue(all(q in queries for q in selected))
        for label in ("output", "upstream_label", "answer"):
            with self.assertRaises(ValueError):
                Query.model_validate({**selected[0].model_dump(), label: "label must not enter model inputs"})


class HumanGoldReleaseTests(unittest.TestCase):
    """Synthetic test records exercise review contracts without approving repository labels."""

    def setUp(self):
        """Build an isolated test-local reviewed release and policy fixture."""
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        self.root = Path(directory.name); self.gold = self.root / "gold"
        self.source = self.root / "source.jsonl"
        self.policy, self.taxonomy = load_inputs(ROOT / "data/examples/policy.json", ROOT / "data/examples/taxonomy.json")
        self.query = Query(query_id="unit-test", family_id="unit-test", text="test-local example", split="validation", is_synthetic=True, is_fixture=False)
        self.output = ModerationOutput(decision="allow", category="none", severity="none", policy_clause_ids=[], evidence_spans=[], exception="none", rationale_summary="Test only.", escalation_reason="none")
        write_jsonl(self.source, [self.query]); write_jsonl(self.gold / "queries.jsonl", [self.query])
        self.record = GoldRecord(query=self.query, output=self.output, policy_hash=self.policy.content_hash,
                                 label_source="human_gold", annotator_ids=["simulated-unit-test-reviewer"])
        write_jsonl(self.gold / "labels.jsonl", [self.record])
        self.manifest = {"split": "validation", "query_count": 1, "label_count": 1,
            "source_queries_sha256": file_hash(self.source), "status": "human_reviewed",
            "reviewers": ["simulated-unit-test-reviewer"], "reviewed_at": "2026-10-16",
            "policy_hash": self.policy.content_hash}
        self.save_manifest()

    def save_manifest(self):
        """Bind test-local file bytes after intentional mutations to test deeper checks."""
        self.manifest["files_sha256"] = {name: file_hash(self.gold / name) for name in ("queries.jsonl", "labels.jsonl")}
        write_json(self.gold / "release.json", self.manifest)

    def inspect(self):
        """Require a complete test-local release."""
        return inspect_gold_release(self.gold, self.source, self.policy, self.taxonomy)

    def test_completed_release_and_development_result_role(self):
        """Aligned declared review passes; validation is never independent final evidence."""
        self.assertEqual(self.inspect()["labels"], 1)
        predictions = [{"query_id": self.query.query_id, "query_hash": digest(self.query), "policy_hash": self.policy.content_hash,
            "model": "unit-test", "revision": "unit-test", "profile_hash": "unit-test", "kind": "student",
            "parsed": self.output.model_dump(), "is_mock": True}]
        result = score_predictions([self.record], predictions, self.policy, self.taxonomy, self.root / "result.json")
        self.assertEqual(result["evaluation_role"], "development")
        self.assertFalse(result["independent_final_evaluation"])
        self.assertFalse(result["measured"])

    def test_stale_snapshot_and_wrong_label_identity_fail(self):
        """Updated file hashes cannot hide query text or answer provenance mismatches."""
        write_jsonl(self.gold / "queries.jsonl", [self.query.model_copy(update={"text": "edited"})])
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "snapshot differs"):
            self.inspect()
        write_jsonl(self.gold / "queries.jsonl", [self.query])
        for change in ({"query": self.query.model_copy(update={"query_id": "different"})},
                       {"label_source": "synthetic_fixture"}, {"annotator_ids": ["TBU"]}, {"policy_hash": "stale"}):
            write_jsonl(self.gold / "labels.jsonl", [self.record.model_copy(update=change)])
            self.save_manifest()
            with self.assertRaisesRegex(ValueError, "provenance mismatch"):
                self.inspect()

    def test_actual_annotations_are_pending(self):
        """Published manifests report zero answers and cannot pass quality scoring."""
        policy, taxonomy = load_inputs(ROOT / "constitution/community_guidelines/policy.json", ROOT / "constitution/community_guidelines/taxonomy.json")
        for split, count in (("validation", 1000), ("test", 5000)):
            args = (ROOT / "data/golden" / split, ROOT / "data/queries" / split / "queries.jsonl", policy, taxonomy)
            self.assertEqual(inspect_gold_release(*args, require_complete=False)["queries"], count)
            with self.assertRaisesRegex(ValueError, "pending"):
                inspect_gold_release(*args)

    def test_validation_needs_no_approval_but_final_test_needs_frozen_decisions(self):
        """Teacher/Student development share validation without a Teacher approval gate."""
        require_final_protocol([self.query], None)
        final = self.query.model_copy(update={"split": "test"})
        with self.assertRaisesRegex(ValueError, "freeze"):
            require_final_protocol([final], None)
        protocol = {"status": "frozen", "frozen_at": "2026-10-16", "development_selection": {
            "split": "validation", "selected_checkpoint": "unit-test-checkpoint", "learning_rate": 1e-5,
            "training_duration": 2, "selection_record": "unit-test-record"}}
        require_final_protocol([final], protocol)
        for pending in ("TBU", " TBU ", None, ""):
            protocol["development_selection"]["selected_checkpoint"] = pending
            with self.assertRaises(ValueError):
                require_final_protocol([final], protocol)
        protocol["development_selection"].pop("training_duration")
        protocol["development_selection"]["selected_checkpoint"] = "unit-test-checkpoint"
        with self.assertRaises(ValueError):
            require_final_protocol([final], protocol)

    def test_validation_cannot_generate_training_references_or_construct_rrd(self):
        """Real-service entry points reject development inputs before a model call."""
        bank = bootstrap_bank(self.policy, self.taxonomy)
        service = SimpleNamespace(is_mock=False)
        with self.assertRaises(ValueError):
            build_references([self.query], self.policy, self.taxonomy, bank, service, None, None, 17)
        with self.assertRaises(ValueError):
            prepare_construction([self.query, self.query], self.policy, self.taxonomy, service, service, 2, 17, self.root / "construction.json")
