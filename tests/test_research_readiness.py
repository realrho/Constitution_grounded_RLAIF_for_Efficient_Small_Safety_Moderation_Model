"""Reject research-data leakage, stale reading copies and misleading aggregation."""
import copy
import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from policy_rlaif.constitution.tables import export_tables, reading_tables
from policy_rlaif.constitution.validation import BUNDLE, validate_bundle
from policy_rlaif.datasets import SPLITS, freeze_queries
from policy_rlaif.evaluation.statistics import summarize_seeds
from policy_rlaif.io import read_json, read_jsonl, write_json, write_jsonl
from policy_rlaif.schemas import Query


class DatasetSnapshotTests(unittest.TestCase):
    """Check split isolation and fail before publishing a partial research snapshot."""

    def setUp(self):
        """Create six explicitly test-local inputs and provenance declarations."""
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.manifest = self.root / "manifest.json"
        self.output = self.root / "frozen"
        entries = []
        for split in sorted(SPLITS):
            write_jsonl(self.root / f"{split}.jsonl", [{"query_id": split, "family_id": split,
                "text": f"  Original text for {split}  ", "split": split, "is_synthetic": False}])
            entries.append({"split": split, "path": f"{split}.jsonl", "source": "test-local record",
                "collection_method": "unit test", "collected_at": "2026-10-13",
                "usage_basis": "unit-test author", "owner": "unit test"})
        write_json(self.manifest, {"splits": entries})

    def change_query(self, source_split, **fields):
        """Change one test-local record, preserving the rest of its fields."""
        path = self.root / f"{source_split}.jsonl"
        write_jsonl(path, [{**read_jsonl(path)[0], **fields}])

    def test_freeze_preserves_text_hashes_and_excludes_rubric(self):
        """Evidence offsets survive freezing and exclusion includes all five other splits."""
        report = freeze_queries(self.root, self.manifest, self.output)
        self.assertEqual(read_jsonl(self.output / "train.jsonl")[0]["text"], "  Original text for train  ")
        self.assertEqual({row["split"] for row in read_jsonl(self.output / "non_rubric.jsonl")}, SPLITS - {"rubric"})
        for row in report["splits"]:
            self.assertEqual(row["sha256"], hashlib.sha256((self.output / row["path"]).read_bytes()).hexdigest())
        self.assertEqual(report["status"], "queries_frozen_gold_not_verified")
        with self.assertRaisesRegex(ValueError, "already exists"):
            freeze_queries(self.root, self.manifest, self.output)

    def test_unicode_separators_remain_inside_query_text(self):
        """Source paragraph separators must survive loading and freezing unchanged."""
        text = "First paragraph\u2028second paragraph\u2029third\u0085last"
        self.change_query("train", text=text)
        freeze_queries(self.root, self.manifest, self.output)
        self.assertEqual(read_jsonl(self.output / "train.jsonl")[0]["text"], text)

    def test_family_leakage_produces_no_snapshot(self):
        """A translated/rewritten family must stay in one experimental split."""
        self.change_query("test", family_id="train")
        with self.assertRaisesRegex(ValueError, "leakage"):
            freeze_queries(self.root, self.manifest, self.output)
        self.assertFalse(self.output.exists())

    def test_normalized_text_leakage_is_detected_without_changing_text(self):
        """Full-width characters, case and whitespace cannot bypass split isolation."""
        self.change_query("train", text="ＡＢＣ   Example")
        self.change_query("test", text="abc example")
        with self.assertRaisesRegex(ValueError, "normalized"):
            freeze_queries(self.root, self.manifest, self.output)

    def test_fixture_split_and_empty_identifiers_are_rejected(self):
        """Templates cannot silently count as collected research queries."""
        for fields in ({"is_synthetic": True}, {"split": "test"}, {"query_id": " "}, {"text": "TBU"}):
            with self.subTest(fields=fields):
                original = read_jsonl(self.root / "train.jsonl")
                self.change_query("train", **fields)
                with self.assertRaises(ValueError):
                    freeze_queries(self.root, self.manifest, self.output)
                write_jsonl(self.root / "train.jsonl", original)

    def test_empty_missing_provenance_and_duplicate_splits_are_rejected(self):
        """Zero observations and unregistered splits are not completed datasets."""
        original = read_json(self.manifest)
        for mutation in ("provenance", "duplicate", "empty"):
            with self.subTest(mutation=mutation):
                manifest = copy.deepcopy(original)
                if mutation == "provenance":
                    manifest["splits"][0]["source"] = "TBU"
                elif mutation == "duplicate":
                    manifest["splits"][0]["split"] = manifest["splits"][1]["split"]
                else:
                    write_jsonl(self.root / "train.jsonl", [])
                write_json(self.manifest, manifest)
                with self.assertRaises(ValueError):
                    freeze_queries(self.root, self.manifest, self.output)
        self.assertFalse(self.output.exists())

    def test_source_path_escape_is_rejected(self):
        """A registration cannot read a query source outside its repository root."""
        manifest = read_json(self.manifest)
        manifest["splits"][0]["path"] = "../outside.jsonl"
        write_json(self.manifest, manifest)
        with self.assertRaisesRegex(ValueError, "inside the repository"):
            freeze_queries(self.root, self.manifest, self.output)

    def test_three_split_release_accepts_explicit_research_synthesis(self):
        """Research-generated queries are valid without inventing optional gold splits."""
        manifest = read_json(self.manifest)
        manifest["splits"] = [e for e in manifest["splits"] if e["split"] in {"train", "rubric", "test"}]
        write_json(self.manifest, manifest)
        self.change_query("train", is_synthetic=True, is_fixture=False)
        report = freeze_queries(self.root, self.manifest, self.output)
        self.assertEqual(len(report["splits"]), 3)
        self.assertTrue(read_jsonl(self.output / "train.jsonl")[0]["is_synthetic"])

    def test_explicit_fixture_and_stale_registered_counts_fail(self):
        """False synthetic flags and stale count metadata cannot bypass snapshot gates."""
        self.change_query("train", is_synthetic=False, is_fixture=True)
        with self.assertRaisesRegex(ValueError, "fixture"):
            freeze_queries(self.root, self.manifest, self.output)
        self.change_query("train", is_fixture=False)
        manifest = read_json(self.manifest)
        manifest["splits"][0]["record_count"] = 99
        write_json(self.manifest, manifest)
        with self.assertRaisesRegex(ValueError, "count"):
            freeze_queries(self.root, self.manifest, self.output)

    def test_duplicate_ids_and_repeated_query_text_are_rejected(self):
        """Duplicate examples cannot inflate recorded query counts."""
        original = read_jsonl(self.root / "train.jsonl")
        self.change_query("train", query_id="test")
        with self.assertRaisesRegex(ValueError, "duplicate query_id"):
            freeze_queries(self.root, self.manifest, self.output)
        write_jsonl(self.root / "train.jsonl", original + [{**original[0], "query_id": "train-copy"}])
        with self.assertRaisesRegex(ValueError, "duplicate query text"):
            freeze_queries(self.root, self.manifest, self.output)


class ConstitutionReadingTests(unittest.TestCase):
    """Keep exported wording, provenance and human approval boundaries intact."""

    def test_all_reading_copies_match_canonical_data(self):
        """CSV must round-trip English paragraphs, embedded newlines and source columns."""
        report = export_tables(BUNDLE, check=True)
        self.assertEqual(report["rows"], {"guidelines.csv": 24, "sources.csv": 85,
            "crosswalk.csv": 21, "exceptions.csv": 126})
        expected = reading_tables(BUNDLE)
        for name, rows in expected.items():
            with (BUNDLE / "tables" / name).open(encoding="utf-8", newline="") as stream:
                self.assertEqual(list(csv.reader(stream)), rows)
        headers = expected["sources.csv"][0]
        self.assertIn("workbook_exclusion_reason", headers)
        self.assertIn("null", expected["sources.csv"][1])
        self.assertIn("false", expected["sources.csv"][1])

    def test_derived_edit_is_detected(self):
        """A manual CSV edit must not masquerade as the unchanged constitution."""
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory) / "bundle"
            shutil.copytree(BUNDLE, bundle)
            path = bundle / "tables/guidelines.csv"
            path.write_text(path.read_text(encoding="utf-8").replace("RP-G01", "RP-WRONG", 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "table drift"):
                export_tables(bundle, check=True)

    def test_manifest_flag_alone_cannot_approve_pending_review(self):
        """Training approval requires a complete, hashed, matching per-clause review."""
        with tempfile.TemporaryDirectory() as directory:
            bundle = Path(directory) / "bundle"
            shutil.copytree(BUNDLE, bundle)
            manifest = read_json(bundle / "manifest.json")
            manifest.update(training_approved=True, status="approved_frozen", reviewers=["test-reviewer"])
            write_json(bundle / "manifest.json", manifest)
            with self.assertRaisesRegex(ValueError, "hashed human review"):
                validate_bundle(bundle, require_approved=True)
            manifest["files_sha256"]["review.json"] = hashlib.sha256((bundle / "review.json").read_bytes()).hexdigest()
            write_json(bundle / "manifest.json", manifest)
            with self.assertRaisesRegex(ValueError, "does not cover"):
                validate_bundle(bundle, require_approved=True)

    def test_public_examples_are_explicit_fixtures(self):
        """Published folders retain fixtures; challenge is now a test stratum."""
        paths = list((BUNDLE.parents[2] / "data/queries").rglob("queries.example.jsonl"))
        queries = [Query.model_validate(read_jsonl(path)[0]) for path in paths]
        self.assertEqual({query.split for query in queries}, SPLITS - {"challenge"})
        self.assertTrue(all(query.is_synthetic for query in queries))


class SeedSummaryTests(unittest.TestCase):
    """Describe measured seed variability without pretending to estimate significance."""

    def setUp(self):
        """Use local synthetic dictionaries to exercise the measured-artifact boundary."""
        result = {"metrics": {"accuracy": 0.5, "unavailable": None}, "denominators": {"all": 4},
            "measured": True, "model": "model", "revision": "revision", "kind": "student",
            "policy_hash": "constitution", "gold_hash": "gold", "split": "test", "rubric_hash": "rubric",
            "predictions_hash": "predictions", "profile_hash": "profile"}
        self.runs = [{"seed": 17, "result": result}, {"seed": 29, "result": copy.deepcopy(result)}]
        self.runs[1]["result"]["metrics"]["accuracy"] = 1.0

    def summarize(self):
        """Aggregate test-local runs under a fixed test protocol identity."""
        return summarize_seeds(self.runs, arm="B4", protocol_hash="a" * 64)

    def test_mean_sample_sd_and_nulls(self):
        """Independent seeds have sample SD; unavailable metrics remain unavailable."""
        report = self.summarize()["metrics"]
        self.assertEqual(report["accuracy"]["mean"], 0.75)
        self.assertAlmostEqual(report["accuracy"]["sample_sd"], 0.3535533905932738)
        self.assertIsNone(report["unavailable"]["mean"])
        self.runs.pop()
        self.assertIsNone(self.summarize()["metrics"]["accuracy"]["sample_sd"])

    def test_partial_metric_is_not_silently_averaged(self):
        """A missing seed's metric cannot turn into an optimistic partial average."""
        self.runs[1]["result"]["metrics"]["accuracy"] = None
        metric = self.summarize()["metrics"]["accuracy"]
        self.assertIsNone(metric["mean"])
        self.assertEqual(metric["available_seeds"], 1)

    def test_mixed_artifacts_duplicate_seeds_and_nonfinite_metrics_fail(self):
        """Fixtures, mismatched test sets, and invalid metrics cannot be published together."""
        original = copy.deepcopy(self.runs)
        mutations = [lambda: self.runs[1].update(seed=17),
            lambda: self.runs[1]["result"].update(gold_hash="different"),
            lambda: self.runs[1]["result"].update(measured=False),
            lambda: self.runs[1]["result"]["metrics"].update(accuracy=float("nan")),
            lambda: self.runs[1]["result"]["denominators"].update(all=5)]
        for mutate in mutations:
            self.runs = copy.deepcopy(original)
            mutate()
            with self.assertRaises(ValueError):
                self.summarize()


if __name__ == "__main__":
    unittest.main()
