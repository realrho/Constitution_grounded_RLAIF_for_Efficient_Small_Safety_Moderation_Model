"""Reject corrupt or unsafe transfers without touching existing user files."""
import hashlib
import importlib.util
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("verify_transfer", Path(__file__).parents[1]/"scripts/verify_transfer.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TransferArchiveTest(unittest.TestCase):
    """Exercise the portable archive boundary with real TAR members and bytes."""

    def setUp(self):
        """Allocate an isolated temporary workspace for each independent case."""
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def archive(self, *, name="hub/model/config.json", payload=b"{}", expected=b"{}", extra=None, link=False, gzip=False):
        """Write a fixture, optionally altering its member type, bytes or membership."""
        path = self.root/("transfer.tgz" if gzip else "transfer.tar")
        records = [{"path": name, "size": len(expected), "sha256": hashlib.sha256(expected).hexdigest()}]
        with tarfile.open(path, "w:gz" if gzip else "w") as archive:
            item = tarfile.TarInfo(name)
            if link:
                item.type, item.linkname = tarfile.SYMTYPE, "outside"
            else:
                item.size = len(payload)
            archive.addfile(item, None if link else io.BytesIO(payload))
            if extra:
                other = tarfile.TarInfo(extra)
                other.size = 2
                archive.addfile(other, io.BytesIO(b"{}"))
            data = json.dumps({"files": records}).encode()
            item = tarfile.TarInfo("export-manifest.json")
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))
        return path, hashlib.sha256(path.read_bytes()).hexdigest()

    def test_valid_tar_and_tgz_verify_then_extract(self):
        """Both formats preserve payload bytes and allow verification without output."""
        for compressed in (False, True):
            path, checksum = self.archive(gzip=compressed)
            result = MODULE.verify_transfer(path, checksum)
            self.assertIsNone(result["extracted_to"])
            target = self.root/("gzip" if compressed else "plain")
            MODULE.verify_transfer(path, checksum, target)
            self.assertEqual((target/"hub/model/config.json").read_bytes(), b"{}")

    def test_wrong_outer_hash_writes_nothing(self):
        """An untrusted archive fails before destination creation."""
        path, _ = self.archive()
        target = self.root/"output"
        with self.assertRaisesRegex(ValueError, "outer archive"):
            MODULE.verify_transfer(path, "0"*64, target)
        self.assertFalse(target.exists())

    def test_wrong_payload_hash_writes_nothing(self):
        """Even a valid outer checksum cannot hide a corrupt internal payload."""
        path, checksum = self.archive(payload=b"[]")
        target = self.root/"output"
        with self.assertRaisesRegex(ValueError, "payload hash"):
            MODULE.verify_transfer(path, checksum, target)
        self.assertFalse(target.exists())

    def test_unsafe_paths_and_links_are_rejected(self):
        """Reject traversal, Windows device paths, aliases and symlinks portably."""
        for name in ("../escape", "/absolute", "C:/drive", "a\\b", "a//b", "a/./b", "NUL.txt", "a. ", "a\nb", "a?b"):
            with self.subTest(name=name):
                path, checksum = self.archive(name=name)
                with self.assertRaises(ValueError):
                    MODULE.verify_transfer(path, checksum)
        path, checksum = self.archive(link=True)
        with self.assertRaises(ValueError):
            MODULE.verify_transfer(path, checksum)

    def test_extra_duplicate_and_case_aliased_members_are_rejected(self):
        """Require exact portable membership, even when the outer hash matches."""
        for extra in ("unexpected.txt", "hub/model/config.json", "HUB/MODEL/CONFIG.JSON"):
            with self.subTest(extra=extra):
                path, checksum = self.archive(extra=extra)
                with self.assertRaises(ValueError):
                    MODULE.verify_transfer(path, checksum)

    def test_existing_destination_is_preserved(self):
        """Never merge an archive into a user's existing directory."""
        path, checksum = self.archive()
        target = self.root/"existing"
        target.mkdir()
        (target/"keep.txt").write_text("user data")
        with self.assertRaisesRegex(ValueError, "must be new"):
            MODULE.verify_transfer(path, checksum, target)
        self.assertEqual((target/"keep.txt").read_text(), "user data")


if __name__ == "__main__":
    unittest.main()
