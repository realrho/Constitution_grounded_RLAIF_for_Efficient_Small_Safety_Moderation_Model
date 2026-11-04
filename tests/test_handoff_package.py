"""Portable handoffs must preserve source identity and never certify missing results."""
import hashlib
import importlib.util
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_handoff", ROOT / "scripts/package_handoff.py")
handoff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handoff)


class HandoffPackageTest(unittest.TestCase):
    """Use a tiny local Git repository; no network, model, GPU or real annotation."""

    def test_roundtrip_git_identity_blocked_status_and_dirty_refusal(self):
        """A fresh offline clone resolves the same HEAD; local secrets stay excluded."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()
            def git(*args):
                """Run Git in the disposable fixture with captured diagnostics."""
                return subprocess.check_output(["git", "-C", str(root), *args], text=True,
                                               stderr=subprocess.PIPE).strip()
            git("init", "-b", "codex/test-handoff")
            (root / "README.md").write_text("synthetic test source\n", encoding="utf-8")
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")
            (root / ".env").write_text("SYNTHETIC_NOT_A_CREDENTIAL=must-not-export\n", encoding="utf-8")
            git("add", "README.md", ".gitignore")
            git("-c", "user.name=Test Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-m", "Synthetic handoff fixture")
            target = Path(tmp) / "handoff.zip"
            manifest = handoff.package(target, None, [], root)
            self.assertEqual(manifest["rrd_state"], "blocked_no_complete_bank")
            self.assertFalse(manifest["gpu_training_verified_by_packaging"])
            self.assertEqual(handoff.verify_archive(target), manifest)
            with zipfile.ZipFile(target) as archive:
                self.assertEqual(set(archive.namelist()), {"repository.bundle", "handoff.json"})
                archive.extract("repository.bundle", tmp)
            clone = Path(tmp) / "clone"
            subprocess.run(["git", "clone", "--branch", manifest["source_branch"],
                            str(Path(tmp) / "repository.bundle"), str(clone)], check=True,
                           capture_output=True, text=True)
            actual = subprocess.check_output(["git", "-C", str(clone), "rev-parse", "HEAD"], text=True).strip()
            self.assertEqual(actual, manifest["source_commit"])
            self.assertFalse((clone / ".env").exists())
            with self.assertRaisesRegex(ValueError, "never overwritten"):
                handoff.package(target, None, [], root)
            (root / "README.md").write_text("uncommitted edit\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "clean worktree"):
                handoff.package(Path(tmp) / "second.zip", None, [], root)

    def test_corruption_extra_member_and_unsafe_paths_are_rejected(self):
        """Verification reads every member and refuses ambiguous or escaping names."""
        with tempfile.TemporaryDirectory() as tmp:
            for variant in ("hash", "extra", "path"):
                with self.subTest(variant=variant):
                    target = Path(tmp) / f"{variant}.zip"
                    name = "../escape" if variant == "path" else "payload"
                    expected = hashlib.sha256(b"original").hexdigest()
                    with zipfile.ZipFile(target, "w") as archive:
                        archive.writestr(name, b"changed" if variant == "hash" else b"original")
                        archive.writestr("handoff.json", json.dumps({"files_sha256": {name: expected}}))
                        if variant == "extra":
                            archive.writestr("unlisted", b"unexpected")
                    with self.assertRaises(ValueError):
                        handoff.verify_archive(target)

    def test_incomplete_or_fixture_bank_cannot_be_packaged_as_real(self):
        """A completion string alone is insufficient; the ledger must also be complete."""
        with tempfile.TemporaryDirectory() as tmp:
            bank = Path(tmp)
            for value in ({"status": "failed", "is_fixture": False},
                          {"status": "complete", "is_fixture": True},
                          {"status": "complete", "is_fixture": False, "files_sha256": {}}):
                with self.subTest(value=value):
                    (bank / "construction_manifest.json").write_text(json.dumps(value), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        handoff.validate_bank(bank)

    def test_description_revision_requires_original_construction(self):
        """A wording overlay cannot replace missing empirical construction evidence."""
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "complete original bank"):
                handoff.package(Path(tmp) / "handoff.zip", None, [],
                                revision=ROOT / "artifacts/rrd/releases/rrd-v8-description-v1")


if __name__ == "__main__":
    unittest.main()
