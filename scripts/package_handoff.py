"""Package committed source and verified RRD evidence for an offline H100 handoff.

No model, package index or remote is contacted. The Git bundle contains reachable
committed history, never the local Git configuration or credential stores. Model
snapshots and Linux wheelhouses are separate, access-controlled transfer items.
An evidence-only package is explicitly blocked, not an experiment-ready release.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

from policy_rlaif.io import read_json
from policy_rlaif.rewards import FrozenRubricProvider
from policy_rlaif.rrd.revision import RELEASE_FILES, file_hash, validate_revision
from policy_rlaif.schemas import PolicySnapshot, Taxonomy, digest

ROOT = Path(__file__).resolve().parents[1]
CONSTRUCTION_FILES = {
    "construction_lock.json", "construction_input.json", "candidate_log.jsonl", "filter_log.jsonl",
    "score_matrix.json", "covariance.json", "weights.json", "rubric_bank.json", "model_calls.jsonl", "progress.json",
}


def validate_bank(directory: Path, root: Path = ROOT) -> dict:
    """Validate a complete, real bank and every construction file before export.

    Args: directory is an immutable rrd-build output; root supplies policy/taxonomy.
    Returns: The validated construction manifest. Raises ValueError for incomplete,
        fixture, changed or incompatible artifacts; IO/schema errors propagate.
    """
    manifest = read_json(directory / "construction_manifest.json")
    if manifest.get("status") != "complete" or manifest.get("is_fixture") is not False:
        raise ValueError("handoff requires a complete, non-fixture RRD construction manifest")
    hashes = manifest.get("files_sha256", {})
    if set(hashes) != CONSTRUCTION_FILES:
        raise ValueError("construction manifest must bind the complete construction ledger")
    for name, expected in hashes.items():
        if file_hash(directory / name) != expected:
            raise ValueError(f"construction file hash mismatch: {name}")
    policy = PolicySnapshot.model_validate(read_json(root / "constitution/community_guidelines/policy.json"))
    taxonomy = Taxonomy.model_validate(read_json(root / "constitution/community_guidelines/taxonomy.json"))
    bank = FrozenRubricProvider().load(directory / "rubric_bank.json", policy, taxonomy)
    if bank.is_fixture or bank.rubric_source != "rrd" or bank.provenance.get("is_mock") is not False:
        raise ValueError("fixture, mock or manual banks cannot be exported as empirical RRD results")
    if bank.content_hash != manifest.get("bank_hash"):
        raise ValueError("bank content hash differs from construction manifest")
    if digest(read_json(directory / "construction_lock.json")) != manifest.get("lock_hash"):
        raise ValueError("construction lock hash mismatch")
    if bank.provenance.get("construction_lock_hash") != manifest["lock_hash"]:
        raise ValueError("bank is not bound to this construction lock")
    return manifest


def verify_archive(path: Path) -> dict:
    """Verify exact members and all bytes without extracting untrusted paths.

    Returns: Parsed handoff manifest. Raises ValueError on duplicates, extra files,
        unsafe paths or mismatched hashes; ZIP/JSON errors propagate.
    """
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("duplicate archive members")
        manifest = json.loads(archive.read("handoff.json"))
        hashes = manifest["files_sha256"]
        if set(names) != set(hashes) | {"handoff.json"}:
            raise ValueError("archive members differ from the handoff manifest")
        for name, expected in hashes.items():
            if name.startswith("/") or "\\" in name or ":" in name or ".." in name.split("/"):
                raise ValueError(f"unsafe archive member: {name}")
            with archive.open(name) as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                    raise ValueError(f"archive hash mismatch: {name}")
        return manifest


def package(out: Path, bank: Path | None, evidence: list[Path], root: Path = ROOT,
            *, revision: Path | None = None) -> dict:
    """Create one write-once ZIP from a clean commit, optional real bank and evidence.

    Args: out must not exist; bank is a completed build or None; evidence are
        explicitly selected private archives, not a recursive output-directory scan.
        revision optionally supplies a verified description overlay for this bank.
    Returns: The handoff manifest after a complete readback. Raises on dirty Git,
        duplicate names, invalid bank, missing files or archive verification failure.
    """
    def git(*args: str) -> str:
        """Run a local Git command; capture diagnostics without shell interpolation."""
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    if out.exists():
        raise ValueError("choose a new output archive; handoffs are never overwritten")
    if revision and bank is None:
        raise ValueError("a description revision requires its complete original bank")
    if git("status", "--porcelain"):
        raise ValueError("commit the intended changes and preserve a clean worktree before packaging")
    bank_manifest = validate_bank(bank, root) if bank else None
    revision_manifest = None
    if revision:
        policy = PolicySnapshot.model_validate(read_json(root / "constitution/community_guidelines/policy.json"))
        taxonomy = Taxonomy.model_validate(read_json(root / "constitution/community_guidelines/taxonomy.json"))
        revision_manifest = validate_revision(revision, policy, taxonomy)
        if revision_manifest["source_bank_hash"] != bank_manifest["bank_hash"]:
            raise ValueError("description revision belongs to another construction bank")
    head, branch = git("rev-parse", "HEAD"), git("symbolic-ref", "--short", "HEAD")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        bundle = Path(temporary) / "repository.bundle"
        git("bundle", "create", str(bundle), "HEAD", f"refs/heads/{branch}")
        files = {"repository.bundle": bundle}
        for path in evidence:
            name = f"evidence/{path.name}"
            if name in files:
                raise ValueError(f"duplicate evidence filename: {path.name}")
            files[name] = path
        if bank:
            for name in sorted(CONSTRUCTION_FILES | {"construction_manifest.json"}):
                files[f"rrd/{name}"] = bank / name
        if revision:
            for name in sorted(RELEASE_FILES | {"release.json"}):
                files[f"rrd_revision/{name}"] = revision / name
        manifest = {
            "schema_version": "closed-network-handoff-v1", "source_commit": head, "source_branch": branch,
            "rrd_state": "complete_real_bank" if bank else "blocked_no_complete_bank",
            "bank_hash": bank_manifest["bank_hash"] if bank_manifest else None,
            "effective_bank_hash": (revision_manifest["bank_hash"] if revision_manifest
                                    else bank_manifest["bank_hash"] if bank_manifest else None),
            "effective_bank_path": ("rrd_revision/rubric_bank.json" if revision_manifest
                                    else "rrd/rubric_bank.json" if bank_manifest else None),
            "description_revision_included": revision_manifest is not None,
            "training_references_49000": "not_generated_by_this_tool",
            "gpu_training_verified_by_packaging": False, "scientific_validation": False,
            "separate_transfer_requirements": [
                "Pinned Teacher and Student snapshots, including tokenizer assets; preserve cache symlinks and blobs.",
                "Separate Linux x86_64 Python 3.11 training and vLLM wheelhouses, build tools and package hashes.",
                "Target host CUDA/driver and offline serving/backward/resume verification; never copy a venv as portable software.",
                "Resource and research authorization for 49,000 references, campaign and final-test access.",
            ],
            "files_sha256": {name: file_hash(path) for name, path in files.items()},
        }
        with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, path in files.items():
                archive.write(path, name)
            archive.writestr("handoff.json", json.dumps(manifest, indent=2) + "\n")
    verify_archive(out)
    return manifest


def main() -> None:
    """Create or verify an archive; print only identities, status and its SHA-256."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--bank", type=Path)
    parser.add_argument("--revision", type=Path)
    parser.add_argument("--evidence", type=Path, action="append", default=[])
    args = parser.parse_args()
    if args.verify and (args.bank or args.evidence or args.revision):
        parser.error("--bank, --revision and --evidence only apply when creating a package")
    manifest = (verify_archive(args.verify) if args.verify else
                package(args.out, args.bank, args.evidence, revision=args.revision))
    path = args.verify or args.out
    print(json.dumps({"archive": str(path), "sha256": file_hash(path), "source_commit": manifest["source_commit"],
                      "rrd_state": manifest["rrd_state"], "files_verified": len(manifest["files_sha256"])}, indent=2))


if __name__ == "__main__":
    main()
