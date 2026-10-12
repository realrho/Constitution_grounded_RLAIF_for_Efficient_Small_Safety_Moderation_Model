"""Regression checks for research policy provenance and experimental scope."""
import importlib.util
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bundle_validator", ROOT / "scripts/validate_policy_bundle.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
BUILD_SPEC = importlib.util.spec_from_file_location("bundle_builder", ROOT / "scripts/build_policy_bundle.py")
BUILDER = importlib.util.module_from_spec(BUILD_SPEC)
BUILD_SPEC.loader.exec_module(BUILDER)


class PolicyBundleTests(unittest.TestCase):
    """Verify source lineage and reject accidental draft promotion or data drift."""

    def test_pinned_bundle_is_traceable(self):
        """All clauses, exception rows and sources must reconcile without model calls."""
        report = MODULE.validate_bundle()
        self.assertEqual(report["source_records"], 85)
        self.assertEqual(report["clauses"], 24)
        self.assertEqual(report["exception_records"], 126)

    def test_draft_is_not_a_training_release(self):
        """A real-source, non-fixture policy still needs recorded human review."""
        with self.assertRaisesRegex(ValueError, "human review"):
            MODULE.validate_bundle(require_approved=True)

    def test_unrecorded_source_edit_is_rejected(self):
        """Tampering with a source mapping must invalidate the bundle hash."""
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "bundle"
            shutil.copytree(MODULE.BUNDLE, copied)
            path = copied / "source_inventory.json"
            value = json.loads(path.read_text(encoding="utf-8"))
            value[0]["url"] = "https://example.invalid/changed"
            path.write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "artifact changed"):
                MODULE.validate_bundle(copied)

    def test_translation_preserves_statuses_and_requires_recorded_meaning(self):
        """Translation must preserve uncertain statuses and reject an unknown source string."""
        original = {"status": ["Yes", "Limited", "General only", "Not stated", "No", "N/A"],
                    "titles": "검색\nExternal Links", "reviewer": None, "row": 6}
        translated = BUILDER.translate_source(original, {"검색": "Search"})
        self.assertEqual(translated, {**original, "titles": "Search\nExternal Links"})
        with self.assertRaisesRegex(ValueError, "Missing English source translation"):
            BUILDER.translate_source("새 원문", {"검색": "Search"})

    def test_english_source_contract_rejects_korean_even_with_updated_hash(self):
        """Rehashing a mixed-language artifact must not bypass the English release contract."""
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "bundle"
            shutil.copytree(MODULE.BUNDLE, copied)
            path = copied / "source_inventory.json"
            value = json.loads(path.read_text(encoding="utf-8"))
            value[0]["title"] = "번역 누락"
            path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
            manifest_path = copied / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files_sha256"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Untranslated Korean"):
                MODULE.validate_bundle(copied)

    def test_reading_copy_and_rrd_references_match_current_policy(self):
        """The team reading copy and RRD preparation must use the same policy version."""
        bundle = MODULE.BUNDLE
        rules = json.loads((bundle / "rules.json").read_text(encoding="utf-8"))
        manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((bundle / "constitution_en.md").read_text(encoding="utf-8"),
                         BUILDER.render_constitution(rules, manifest["bundle_version"]))
        from policy_rlaif.rrd.catalog import evaluator_catalog
        from policy_rlaif.rrd.construction import ConstructionConfig
        from policy_rlaif.schemas import PolicySnapshot, Taxonomy
        policy = PolicySnapshot.model_validate(json.loads((bundle / "policy.json").read_text(encoding="utf-8")))
        taxonomy = Taxonomy.model_validate(json.loads((bundle / "taxonomy.json").read_text(encoding="utf-8")))
        config = ConstructionConfig.model_validate(json.loads((ROOT / "configs/rrd/default.json").read_text()))
        catalog = evaluator_catalog(policy, taxonomy)
        self.assertTrue(set(config.required_targets) <= {item.target for item in catalog.values()})


if __name__ == "__main__":
    unittest.main()
