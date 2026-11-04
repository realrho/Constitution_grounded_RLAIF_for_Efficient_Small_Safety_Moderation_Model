"""Verify manifest-bound TAR/TGZ transfers before optional isolated extraction.

Uses only Python's standard library, so model/dependency archives can be checked
before the offline environment is installed. Obtain the outer SHA-256 through the
approved transfer channel; an archive cannot authenticate its own manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tarfile
from pathlib import Path, PurePosixPath


def _portable_name(name: str) -> bool:
    """Return whether a TAR member name is safe on both Windows and Linux.

    Args: name is the untrusted POSIX-style member path, not a filesystem path.
    Returns: False for traversal, aliases, device names or noncanonical spelling.
    """
    path = PurePosixPath(name)
    devices = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
               *(f"LPT{i}" for i in range(1, 10))}
    return (bool(name) and name != "." and name == path.as_posix()
            and not path.is_absolute() and not any(char in name for char in '\\:<>"|?*')
            and all(ord(char) >= 32 for char in name)
            and ".." not in path.parts
            and all(part == part.rstrip(". ") and part.split(".")[0].upper() not in devices
                    for part in path.parts))


def verify_transfer(path: Path, expected_sha256: str, destination: Path | None = None) -> dict:
    """Check the outer hash, exact membership and every payload before extracting.

    Args: path is an immutable TAR/TGZ; expected_sha256 comes from the sender;
        destination, if supplied, must not exist. Omitting it performs verification only.
    Returns: Measured checksum, member count and byte count, plus extraction path.
    Raises: ValueError on an unsafe, altered or incomplete archive or existing target;
        filesystem, TAR and JSON errors propagate. No existing file is overwritten.
    Physical-order passes keep decompression linear in archive size. Memory is
    bounded by the manifest/member index and one streaming file buffer.
    """
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
        raise ValueError("expected SHA-256 must contain 64 hexadecimal characters")
    if destination is not None and destination.exists():
        raise ValueError("extraction destination must be new")
    with path.open("rb") as source:
        checksum = hashlib.file_digest(source, "sha256").hexdigest()
        if checksum != expected_sha256.lower():
            raise ValueError("outer archive SHA-256 mismatch")
        source.seek(0)
        with tarfile.open(fileobj=source, mode="r:*") as archive:
            members = archive.getmembers()
            names = [member.name for member in members]
            if len({name.casefold() for name in names}) != len(names):
                raise ValueError("duplicate or case-aliased archive members")
            if any(not member.isfile() or not _portable_name(member.name) for member in members):
                raise ValueError("nonregular or unsafe archive member")
            if "export-manifest.json" not in names:
                raise ValueError("missing export-manifest.json")
            if archive.getmember("export-manifest.json").size > 10 * 1024 * 1024:
                raise ValueError("transfer manifest exceeds the 10 MiB limit")
            manifest = json.load(archive.extractfile("export-manifest.json"))
            entries = manifest["files"]
            records = {entry["path"]: entry for entry in entries}
            if (len(records) != len(entries) or "export-manifest.json" in records
                    or set(names) != set(records) | {"export-manifest.json"}):
                raise ValueError("archive membership differs from manifest")
            total = 0
            # A manifest may sort paths differently from the TAR. Traversing its
            # order makes gzip repeatedly decompress earlier checkpoints on seek.
            # Read physical member order so each verification pass stays linear.
            for member in members:
                name = member.name
                if name == "export-manifest.json":
                    continue
                record = records[name]
                if (type(record["size"]) is not int
                        or record["size"] < 0 or not re.fullmatch(r"[0-9a-f]{64}", record["sha256"])):
                    raise ValueError("invalid payload manifest record")
                with archive.extractfile(member) as payload:
                    actual = hashlib.file_digest(payload, "sha256").hexdigest()
                if member.size != record["size"] or actual != record["sha256"]:
                    raise ValueError(f"payload hash or size mismatch: {name}")
                total += member.size
            if destination is not None:
                # Verify all payloads before creating output. Never use extractall:
                # explicit regular files and exclusive writes also avoid symlink handling.
                destination.mkdir(parents=True)
                for member in members:
                    output = destination.joinpath(*PurePosixPath(member.name).parts)
                    output.parent.mkdir(parents=True, exist_ok=True)
                    if not output.resolve().is_relative_to(destination.resolve()):
                        raise ValueError("extraction escaped destination")
                    with archive.extractfile(member) as payload, output.open("xb") as target:
                        for chunk in iter(lambda: payload.read(4 * 1024 * 1024), b""):
                            target.write(chunk)
    return {"status": "verified", "sha256": checksum, "payload_files": len(records),
            "payload_bytes": total, "archive_members": len(members),
            "extracted_to": str(destination.resolve()) if destination is not None else None}


def main() -> None:
    """Verify one explicitly named archive; optional extraction never overwrites."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify_transfer(args.archive, args.sha256, args.destination), indent=2))


if __name__ == "__main__":
    main()
