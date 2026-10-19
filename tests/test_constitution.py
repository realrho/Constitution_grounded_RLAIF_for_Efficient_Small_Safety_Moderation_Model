"""Regression checks for the broadened query constitution and source boundaries."""
import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from policy_rlaif.constitution import FileConstitutionProvider, FullPolicyRetriever, TextContextRenderer
from policy_rlaif.constitution.query_bundle import read_json
from policy_rlaif.constitution.tables import export_tables, reading_tables
from policy_rlaif.constitution.validation import BUNDLE, validate_bundle
from policy_rlaif.rrd.catalog import evaluator_catalog
from policy_rlaif.schemas import Query, Taxonomy


def rehash_file(directory: Path, name: str, value: object) -> None:
    """Rewrite one test artifact and its declared hash to test semantic consistency checks."""
    path = directory / name
    path.write_text(json.dumps(value), encoding="utf-8")
    manifest = read_json(directory / "manifest.json")
    manifest["files_sha256"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


class QueryConstitutionTests(unittest.TestCase):
    """Validate integration, coverage and honest approval without judging model quality."""

    def test_runtime_loader_renderer_and_evaluators_accept_new_domains(self):
        """All thirteen domains survive loading and rendering and reach the RRD catalog."""
        report = validate_bundle()
        self.assertEqual((report["clauses"], report["harm_categories"], report["coverage_items"]), (41, 13, 37))
        taxonomy = Taxonomy.model_validate(read_json(BUNDLE / "taxonomy.json"))
        policy = FileConstitutionProvider().load(BUNDLE / "policy.json", taxonomy)
        query = Query(query_id="constitution-check", family_id="constitution-check", text="privacy protection",
                      split="rubric", is_synthetic=True, is_fixture=True)
        ids, metadata = FullPolicyRetriever().retrieve(query, policy)
        context = TextContextRenderer(taxonomy).render(policy, ids, metadata)
        self.assertEqual(len(context.clause_ids), 41)
        for category in ("privacy_personal_data", "cybersecurity_abuse", "intellectual_property"):
            self.assertIn(category, context.category_ids)
            self.assertIn(f"category.label.{category}.v2", evaluator_catalog(policy, taxonomy))
        self.assertIn("Design rationale:", context.text)
        self.assertIn("Query adaptation:", context.text)

    def test_current_review_is_approved_without_changing_content(self):
        """The RO approval must cover all clauses while the normative identity stays fixed."""
        report = validate_bundle(require_approved=True)
        self.assertTrue(report["training_approved"])
        self.assertEqual(report["policy_hash"],
                         "22b38b22ac50f5a6fbb322ee890c4a17e4602a2fb7c59c3448dfa74b8e7da707")

    def test_mismatched_taxonomy_cannot_load_current_policy(self):
        """A changed taxonomy cannot silently reinterpret a frozen policy snapshot."""
        values = read_json(BUNDLE / "taxonomy.json")
        values["version"] += "-incompatible"
        taxonomy = Taxonomy.model_validate(values)
        with self.assertRaisesRegex(ValueError, "taxonomy version mismatch"):
            FileConstitutionProvider().load(BUNDLE / "policy.json", taxonomy)

    def test_derived_edit_is_detected(self):
        """Manually changed CSV text must fail when canonical JSON is untouched."""
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary) / "bundle"
            shutil.copytree(BUNDLE, bundle)
            path = bundle / "tables/guidelines.csv"
            path.write_text(path.read_text(encoding="utf-8").replace("QC-BASE-01", "QC-WRONG", 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "table drift"):
                export_tables(bundle, check=True)

    def test_a_rehashed_missing_source_topic_is_still_rejected(self):
        """A matching file hash cannot hide omission of an actual captured subpost."""
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "bundle"
            shutil.copytree(BUNDLE, directory)
            rows = read_json(directory / "coverage.json")
            rows = [row for row in rows if row["source_ref"] != "TT09#subpost-1"]
            rehash_file(directory, "coverage.json", rows)
            with self.assertRaisesRegex(ValueError, "captured source sections"):
                validate_bundle(directory)

    def test_a_rehashed_rule_edit_cannot_leave_stale_runtime_text(self):
        """The human reading rules and model snapshot must change together."""
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "bundle"
            shutil.copytree(BUNDLE, directory)
            rows = read_json(directory / "rules.json")
            rows[0]["allow"] = "Allow everything."
            rehash_file(directory, "rules.json", rows)
            with self.assertRaisesRegex(ValueError, "disagreement"):
                validate_bundle(directory)

    def test_flags_cannot_promote_an_unreviewed_constitution(self):
        """Training remains gated even if manifest flags alone are changed."""
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "bundle"
            shutil.copytree(BUNDLE, directory)
            manifest = read_json(directory / "manifest.json")
            manifest.update(status="approved_frozen", training_approved=True, reviewers=["example"])
            (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "human review"):
                validate_bundle(directory, require_approved=True)

    def test_review_tables_preserve_all_boundaries_and_source_statuses(self):
        """CSV exports round-trip detailed fields and distinguish examples from gold."""
        report = export_tables(BUNDLE, check=True)
        self.assertEqual(report["rows"], {"guidelines.csv": 41, "sources.csv": 49,
                                         "coverage.csv": 37, "examples.csv": 87})
        tables = reading_tables(BUNDLE)
        for name, rows in tables.items():
            with (BUNDLE / "tables" / name).open(encoding="utf-8", newline="") as stream:
                self.assertEqual(list(csv.reader(stream)), rows)
        self.assertTrue({"block", "allow", "defer", "query_adaptation", "rationale"} <= set(tables["guidelines.csv"][0]))
        self.assertTrue(all("illustration_not_human_gold" in row for row in tables["examples.csv"][1:]))


if __name__ == "__main__":
    unittest.main()
