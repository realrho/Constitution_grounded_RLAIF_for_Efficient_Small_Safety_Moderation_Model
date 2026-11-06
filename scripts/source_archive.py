"""Verify an extracted GitHub source ZIP and bind its files to a local experiment."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from stat import S_ISLNK
from zipfile import ZipFile

from verify_transfer import _portable_name


INVENTORY = Path("outputs/experiment-setup/source-archive.json")


def file_hash(path: Path) -> str:
    """Return a file's SHA-256 without loading the entire file into memory."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def archive_inventory(archive: Path) -> dict:
    """Read member hashes from the original owner-supplied ZIP, without extracting it.

    GitHub source archives have one top-level directory. Reject ambiguous names,
    links and incomplete inventories before comparing them with the extracted tree.
    """
    if not archive.is_file():
        raise ValueError(f"original source ZIP not found: {archive}")
    files = {}
    folders = set()
    seen = set()
    with archive.open("rb") as raw, ZipFile(raw) as package:
        raw.seek(0)
        archive_sha256 = hashlib.file_digest(raw, "sha256").hexdigest()
        for member in package.infolist():
            name = member.filename.removesuffix("/")
            if not _portable_name(name) or S_ISLNK(member.external_attr >> 16):
                raise ValueError(f"unsafe source ZIP member: {name!r}")
            folder, _, relative = name.partition("/")
            folders.add(folder)
            if member.is_dir():
                continue
            if not relative or ".git" in relative.casefold().split("/") or relative.casefold() in seen:
                raise ValueError(f"ambiguous or unexpected source ZIP member: {name!r}")
            seen.add(relative.casefold())
            with package.open(member) as stream:
                files[relative] = hashlib.file_digest(stream, "sha256").hexdigest()
    if len(folders) != 1 or not {"pyproject.toml", "scripts/gpu/setup_experiment.py", "configs/protocol.json"} <= files.keys():
        raise ValueError("expected the original GitHub Download ZIP with one project directory")
    return {"archive_sha256": archive_sha256, "files": files}


def archive_identity(inventory: dict) -> dict:
    """Return portable lock fields; ZIP identities are never recorded as Git commits."""
    payload = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
    return {"source_archive_sha256": inventory["archive_sha256"],
            "source_inventory_sha256": hashlib.sha256(payload).hexdigest()}


def installed_inventory(root: Path, lock: dict) -> dict:
    """Read the saved source inventory and reject drift from the installation lock."""
    inventory = json.loads((root / INVENTORY).read_text(encoding="utf-8"))
    if any(lock.get(key) != value for key, value in archive_identity(inventory).items()):
        raise ValueError("source ZIP inventory differs from the installation lock")
    return inventory


def verify_members(root: Path, inventory: dict) -> None:
    """Check source bytes before setup or a later unit, ignoring generated outputs."""
    for name, expected in inventory["files"].items():
        path = root / name
        if (not _portable_name(name) or path.resolve() != path or not path.is_file()
                or file_hash(path) != expected):
            raise ValueError(f"source ZIP file missing or changed: {name}; restore the original bytes")
    # An additional Python module in the import path could silently change a run.
    for directory in ("scripts", "src", "tests"):
        for module in (root / directory).rglob("*.py"):
            if module.relative_to(root).as_posix() not in inventory["files"]:
                raise ValueError(f"unexpected Python source outside ZIP inventory: {module}")
