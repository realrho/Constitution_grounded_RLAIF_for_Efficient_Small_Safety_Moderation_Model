"""Verify shared development isolation and human Gold identity without model calls."""
import importlib.util
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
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

    def test_test_amendment_preserves_source_identity_and_lineage(self):
        """A recorded replacement is reproducible and rejects baseline or lineage drift."""
        spec = importlib.util.spec_from_file_location("allocation_builder", ROOT / "scripts/build_validation_split.py")
        module = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
            spec.loader.exec_module(module)
        query = {"query_id": "old", "text": "original request", "family_id": "family", "split": "test"}
        origin = {"query_id": "old", "source_row": 7, "split": "test"}
        replacement = {**query, "query_id": "new", "text": "short request"}
        amendment = {"metadata": {"replaced": {"old": "new"}}, "previous_query_hash": digest(query),
                     "query": replacement, "provenance": {**origin, "query_id": "new"}}
        self.assertEqual(module.amend_test([(query, origin)], amendment), [(replacement, amendment["provenance"])])
        for section, key, value in (("query", "family_id", "other"), ("provenance", "source_row", 8)):
            changed = copy.deepcopy(amendment)
            changed[section][key] = value
            with self.subTest(section=section), self.assertRaisesRegex(ValueError, "lineage"):
                module.amend_test([(query, origin)], changed)
        with self.assertRaisesRegex(ValueError, "identity"):
            module.amend_test([({**query, "text": "changed source"}, origin)], amendment)

    def test_preflight_does_not_require_teacher_approval_or_gold_for_smoke(self):
        """Pending annotations never gate execution; the approved constitution bundle is still verified."""
        spec = importlib.util.spec_from_file_location("preflight", ROOT / "scripts/preflight.py")
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        report = module.inspect_settings(ROOT, "construction")
        self.assertFalse(any("gold" in issue.lower() or "qualification" in issue.lower() for issue in report["issues"]))
        self.assertFalse(any("constitution bundle" in issue for issue in report["issues"]))
        # A synthetic draft still fails even though the real constitution is now approved.
        with patch.object(module, "validate_bundle", side_effect=ValueError("review pending")):
            draft_report = module.inspect_settings(ROOT, "construction")
        self.assertTrue(any("constitution bundle" in issue for issue in draft_report["issues"]))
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

    def test_traceable_ai_assistance_requires_every_provenance_field(self):
        """Missing draft identities cannot be silently upgraded to fully traceable Gold."""
        values = {**self.record.model_dump(), "label_source": "ai_assisted_human_reviewed",
            "draft_model": "unit-test-draft", "draft_model_revision": "test-revision",
            "draft_prompt_sha256": "a" * 64, "draft_output_sha256": "b" * 64,
            "edited_fields": ["decision"], "reviewer_ids": self.record.annotator_ids,
            "reviewed_at": "2026-10-20T00:00:00+00:00", "audit_subset": False}
        record = GoldRecord.model_validate(values)
        for key in ("draft_model", "draft_model_revision", "draft_prompt_sha256",
                    "draft_output_sha256", "edited_fields", "reviewer_ids", "reviewed_at", "audit_subset"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                GoldRecord.model_validate({k: v for k, v in values.items() if k != key})
        write_jsonl(self.gold / "labels.jsonl", [record])
        self.manifest["audit"] = {"subset_size": 0, "agreement_summary": None}
        self.save_manifest()
        self.assertEqual(self.inspect()["labels"], 1)
        self.manifest["audit"]["subset_size"] = 1
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "audit summary"):
            self.inspect()
        self.assertNotIn("draft_model", self.record.model_dump())

    def test_importer_preserves_bytes_and_never_overwrites_or_fills(self):
        """A checked import copies source bytes; missing historical evidence stays explicit."""
        spec = importlib.util.spec_from_file_location("ingest_gold", ROOT / "scripts/ingest_gold.py")
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        destination = self.root / "imported"
        result = module.ingest(self.gold, self.source, destination, "validation", self.policy, self.taxonomy)
        self.assertFalse(result["failures"])
        self.assertEqual((destination / "queries.jsonl").read_bytes(), self.source.read_bytes())
        self.assertEqual((destination / "labels.jsonl").read_bytes(), (self.gold / "labels.jsonl").read_bytes())
        with self.assertRaisesRegex(ValueError, "destination exists"):
            module.ingest(self.gold, self.source, destination, "validation", self.policy, self.taxonomy)
        self.manifest["annotation_method"] = "ai_assisted_human_annotation"
        self.save_manifest()
        rejected = self.root / "rejected"
        result = module.ingest(self.gold, self.source, rejected, "validation", self.policy, self.taxonomy)
        self.assertEqual(result["failures"][0]["query_id"], self.query.query_id)
        self.assertFalse(rejected.exists())
        self.manifest["draft_provenance"] = {"status": "unavailable_in_source",
            "missing_fields": ["initial_draft_model"], "owner_confirmation_recorded_at": "2026-10-20T00:00:00Z",
            "note": "Synthetic owner confirmation for this fixture only."}
        self.save_manifest()
        self.assertFalse(module.ingest(self.gold, self.source, rejected, "validation",
                                      self.policy, self.taxonomy, check_only=True)["failures"])
        self.assertFalse(rejected.exists())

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

    def test_imported_gold_is_complete_for_every_source_query(self):
        """Validation and test Gold each answer every authoritative input exactly once."""
        policy, taxonomy = load_inputs(ROOT / "constitution/community_guidelines/policy.json", ROOT / "constitution/community_guidelines/taxonomy.json")
        for split, count in (("validation", 1000), ("test", 5000)):
            args = (ROOT / "data/golden" / split, ROOT / "data/queries" / split / "queries.jsonl", policy, taxonomy)
            # Only counts and IDs are asserted; sealed test answers are never printed.
            report = inspect_gold_release(*args)
            self.assertEqual((report["queries"], report["labels"], len(report["records"])), (count, count, count))
            self.assertEqual((report["status"], report["excluded_query_ids"]), ("human_reviewed", []))
            self.assertEqual((args[0] / "queries.jsonl").read_bytes(), args[1].read_bytes())

    def test_supplementary_review_times_are_bound_to_listed_answers(self):
        """A later single-answer review keeps its own time; unlisted rows keep the release time."""
        row = {"query_id": self.query.query_id, "query_hash": digest(self.query),
               "label_basis": "human_decision/constructed", "review_mode": "explicit_decision",
               "reviewer_ids": self.record.annotator_ids, "reviewed_at": "2026-10-21T11:22:14+00:00"}
        write_jsonl(self.gold / "review_provenance.jsonl", [row])
        self.manifest["label_basis_counts"] = {"human_decision/constructed": 1}
        def save(supplementary):
            self.manifest["supplementary_reviews"] = supplementary
            self.save_manifest()
            self.manifest["files_sha256"]["review_provenance.jsonl"] = file_hash(self.gold / "review_provenance.jsonl")
            write_json(self.gold / "release.json", self.manifest)
        entry = {"revision": "unit-test-v1", "reviewed_at": row["reviewed_at"],
                 "reviewers": self.record.annotator_ids, "query_ids": [self.query.query_id]}
        save([entry])
        self.assertEqual(self.inspect()["labels"], 1)
        for change in ({"reviewed_at": "not-a-date"}, {"reviewers": ["other"]}, {"query_ids": ["missing"]},
                       {"revision": " "}, {"reviewed_at": "2026-10-22T00:00:00+00:00"}):
            save([{**entry, **change}])
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.inspect()
        save([entry, entry])
        with self.assertRaisesRegex(ValueError, "unique"):
            self.inspect()
        save([])
        with self.assertRaisesRegex(ValueError, "disagrees"):
            self.inspect()

    def test_pending_gold_is_still_reported_without_placeholder_labels(self):
        """Other unfinished releases cannot acquire apparent completed labels."""
        for name in ("queries.jsonl", "labels.jsonl"):
            (self.gold / name).unlink()
        self.manifest.update(status="pending_human_annotation", label_count=0)
        write_json(self.gold / "release.json", self.manifest)
        report = inspect_gold_release(self.gold, self.source, self.policy, self.taxonomy, require_complete=False)
        self.assertEqual(report["labels"], 0)
        with self.assertRaisesRegex(ValueError, "pending"):
            self.inspect()

    def test_blocked_alignment_never_becomes_a_scoring_bypass(self):
        """A partial release must enumerate real omissions and cannot return scorable records."""
        omitted = self.query.model_copy(update={"query_id": "omitted", "family_id": "omitted"})
        write_jsonl(self.source, [self.query, omitted])
        write_jsonl(self.gold / "queries.jsonl", [self.query, omitted])
        self.manifest.update(query_count=2, source_queries_sha256=file_hash(self.source),
                             status="blocked_query_alignment", unresolved_query_ids=["omitted"])
        self.save_manifest()
        report = inspect_gold_release(self.gold, self.source, self.policy, self.taxonomy, require_complete=False)
        self.assertEqual(report["unresolved_query_ids"], ["omitted"])
        self.assertNotIn("records", report)
        with self.assertRaisesRegex(ValueError, "alignment is blocked"):
            self.inspect()
        self.manifest["unresolved_query_ids"] = ["wrong"]
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "exactly the missing"):
            self.inspect()
        self.manifest.update(status="human_reviewed", unresolved_query_ids=[])
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.inspect()

    def test_recorded_exclusions_are_rule_bound_and_drop_only_excluded_predictions(self):
        """Only packet-recorded deletions equal to the missing IDs become scoring exclusions."""
        omitted = self.query.model_copy(update={"query_id": "omitted", "family_id": "omitted"})
        write_jsonl(self.source, [self.query, omitted])
        write_jsonl(self.gold / "queries.jsonl", [self.query, omitted])
        exclusion = {"rule": "packet_recorded_deletion_v1", "revision": "unit-test-v1", "query_ids": ["omitted"]}
        self.manifest.update(query_count=2, source_queries_sha256=file_hash(self.source),
                             status="complete_with_recorded_exclusions", scoring_exclusions=exclusion,
                             exclusions=[{"query_id": "omitted", "reason": "delete this query"}])
        self.save_manifest()
        report = self.inspect()
        self.assertEqual((report["excluded_query_ids"], len(report["records"])), (["omitted"], 1))
        for change in ({"rule": "manual_choice"}, {"revision": " "}, {"query_ids": []},
                       {"query_ids": ["omitted", "omitted"]}, {"query_ids": ["unit-test"]}):
            self.manifest["scoring_exclusions"] = {**exclusion, **change}
            self.save_manifest()
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.inspect()
        self.manifest.update(scoring_exclusions=exclusion, exclusions=[])
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "packet deletion record"):
            self.inspect()
        self.manifest.update(exclusions=[{"query_id": "omitted"}], unresolved_query_ids=["omitted"])
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "unresolved"):
            self.inspect()
        self.manifest.pop("unresolved_query_ids")
        self.save_manifest()
        def prediction(query):
            return {"query_id": query.query_id, "query_hash": digest(query), "policy_hash": self.policy.content_hash,
                    "model": "unit-test", "revision": "unit-test", "profile_hash": "unit-test", "kind": "student",
                    "parsed": self.output.model_dump(), "is_mock": True}
        result = score_predictions(self.inspect()["records"], [prediction(self.query), prediction(omitted)],
                                   self.policy, self.taxonomy, self.root / "excluded.json",
                                   excluded_query_ids=["omitted"])
        self.assertEqual(result["scoring_exclusions"], {"query_ids": ["omitted"],
                         "dropped_prediction_ids": ["omitted"], "scored_n": 1})
        with self.assertRaisesRegex(ValueError, "cannot remove answered"):
            score_predictions([self.record], [prediction(self.query)], self.policy, self.taxonomy,
                              self.root / "bad.json", excluded_query_ids=["unit-test"])

    def test_review_identity_date_and_taxonomy_are_not_freeform_claims(self):
        """Review metadata must bind the answer annotator and the current taxonomy."""
        for key, bad in (("reviewers", ["different-reviewer"]), ("reviewed_at", "not-a-date"),
                         ("taxonomy_hash", "stale")):
            old = self.manifest.get(key)
            self.manifest[key] = bad
            self.save_manifest()
            with self.assertRaises(ValueError):
                self.inspect()
            if old is None:
                self.manifest.pop(key)
            else:
                self.manifest[key] = old

    def test_bulk_approval_disclosure_is_bound_to_each_answer(self):
        """Hash updates cannot conceal missing IDs, changed review modes or false counts."""
        row = {"query_id": self.query.query_id, "query_hash": digest(self.query),
               "label_basis": "ai_draft_accepted", "review_mode": "bulk_approval",
               "reviewer_ids": self.record.annotator_ids, "reviewed_at": self.manifest["reviewed_at"]}
        self.manifest["label_basis_counts"] = {"ai_draft_accepted": 1}
        for change in ({}, {"query_id": "wrong"}, {"review_mode": "explicit_decision"},
                       {"query_hash": "stale"}, {"reviewer_ids": ["wrong"]}):
            write_jsonl(self.gold / "review_provenance.jsonl", [{**row, **change}])
            self.save_manifest()
            self.manifest["files_sha256"]["review_provenance.jsonl"] = file_hash(self.gold / "review_provenance.jsonl")
            write_json(self.gold / "release.json", self.manifest)
            if not change:
                self.assertEqual(self.inspect()["labels"], 1)
            else:
                with self.assertRaises(ValueError):
                    self.inspect()
        write_jsonl(self.gold / "review_provenance.jsonl", [row])
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, "require hashed"):
            self.inspect()
        self.manifest["files_sha256"]["review_provenance.jsonl"] = file_hash(self.gold / "review_provenance.jsonl")
        self.manifest["label_basis_counts"] = {"ai_draft_accepted": 2}
        write_json(self.gold / "release.json", self.manifest)
        with self.assertRaisesRegex(ValueError, "label-basis counts disagree"):
            self.inspect()

    def test_validation_needs_no_approval_but_final_test_needs_frozen_decisions(self):
        """Teacher/Student development share validation without a Teacher approval gate."""
        require_final_protocol([self.query], None)
        final = self.query.model_copy(update={"split": "test"})
        with self.assertRaisesRegex(ValueError, "freeze"):
            require_final_protocol([final], None)
        protocol = {"status": "frozen", "frozen_at": "2026-10-16", "development_selection": {
            "split": "validation", "selected_checkpoint": "unit-test-checkpoint", "learning_rate": 1e-5,
            "training_duration": 2, "selection_record": "unit-test-record"}}
        selection = {"split": "validation", "selected_checkpoint": "unit-test-checkpoint", "adapter_hash": "c" * 64}
        with self.assertRaisesRegex(ValueError, "selection record"):
            require_final_protocol([final], protocol)
        require_final_protocol([final], protocol, selection)
        require_final_protocol([final], protocol, trained_adapter=False)  # Teacher/guard/base comparators
        with self.assertRaisesRegex(ValueError, "selection record"):
            require_final_protocol([final], protocol, {**selection, "split": "test"})
        protocol["development_selection"]["selected_checkpoint"] = "rule:checkpoint_selection"
        require_final_protocol([final], protocol, selection)
        for pending in ("TBU", " TBU ", None, ""):
            protocol["development_selection"]["selected_checkpoint"] = pending
            with self.assertRaises(ValueError):
                require_final_protocol([final], protocol, selection)
        protocol["development_selection"].pop("training_duration")
        protocol["development_selection"]["selected_checkpoint"] = "unit-test-checkpoint"
        with self.assertRaises(ValueError):
            require_final_protocol([final], protocol, selection)

    def test_validation_cannot_generate_training_references_or_construct_rrd(self):
        """Real-service entry points reject development inputs before a model call."""
        bank = bootstrap_bank(self.policy, self.taxonomy)
        service = SimpleNamespace(is_mock=False)
        with self.assertRaises(ValueError):
            build_references([self.query], self.policy, self.taxonomy, bank, service, None, None, 17)
        with self.assertRaises(ValueError):
            prepare_construction([self.query, self.query], self.policy, self.taxonomy, service, service, 2, 17, self.root / "construction.json")
