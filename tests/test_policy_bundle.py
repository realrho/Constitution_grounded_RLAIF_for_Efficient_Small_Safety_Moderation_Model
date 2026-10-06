"""Regression checks for research policy provenance and experimental scope."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bundle_validator", ROOT / "scripts/validate_policy_bundle.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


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


if __name__ == "__main__":
    unittest.main()
