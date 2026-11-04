"""Reject corrupt or unsafe transfers without touching existing user files."""
import hashlib
import importlib.util
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def archive(self, *, name="hub/model/config.json", payload=b"{}", expected=b"{}",
                extra=None, link=False, gzip=False, manifest_self_entry=False):
        """Write a fixture, optionally altering its member type, bytes or membership."""
        path = self.root/("transfer.tgz" if gzip else "transfer.tar")
        records = [{"path": name, "size": len(expected), "sha256": hashlib.sha256(expected).hexdigest()}]
        if manifest_self_entry:
            records.append({"path": "export-manifest.json", "size": 0, "sha256": "0"*64})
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

    def test_manifest_cannot_skip_a_self_referential_payload(self):
        """The manifest is metadata, never an unchecked member of its own payload list."""
        path, checksum = self.archive(manifest_self_entry=True, gzip=True)
        target = self.root/"output"
        with self.assertRaisesRegex(ValueError, "membership"):
            MODULE.verify_transfer(path, checksum, target)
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

    def test_reordered_manifest_does_not_rewind_each_gzip_payload(self):
        """Keep decompression linear even when manifest and archive orders differ."""
        path = self.root/"reordered.tgz"
        payloads = [(name, (name*100).encode()) for name in ("zeta", "alpha", "mu", "beta")]
        records = [{"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                   for name, data in reversed(payloads)]
        with tarfile.open(path, "w:gz") as archive:
            for name, data in [*payloads, ("export-manifest.json", json.dumps({"files": records}).encode())]:
                member = tarfile.TarInfo(name)
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))
        offsets = []
        original_extractfile = tarfile.TarFile.extractfile

        def observe_payload_reads(archive, member):
            """Record requested payload offsets without changing TAR IO behavior."""
            info = archive.getmember(member) if isinstance(member, str) else member
            if info.name != "export-manifest.json":
                offsets.append(info.offset_data)
            return original_extractfile(archive, member)

        with patch.object(tarfile.TarFile, "extractfile", observe_payload_reads):
            MODULE.verify_transfer(path, hashlib.sha256(path.read_bytes()).hexdigest(), self.root/"restored")
        # One restart between complete verification and extraction is sufficient;
        # repeated backward payload reads imply repeated gzip decompression.
        self.assertLessEqual(sum(right < left for left, right in zip(offsets, offsets[1:])), 1)
        for name, data in payloads:
            self.assertEqual((self.root/"restored"/name).read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
