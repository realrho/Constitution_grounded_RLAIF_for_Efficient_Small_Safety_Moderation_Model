"""Create or verify an approved description-only RRD release without model calls."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from package_handoff import validate_bank
from policy_rlaif.io import read_json
from policy_rlaif.rewards import FrozenRubricProvider
from policy_rlaif.rrd.revision import RELEASE_FILES, file_hash, revise_bank, validate_revision
from policy_rlaif.schemas import PolicySnapshot, Taxonomy

ROOT = Path(__file__).resolve().parents[1]


def write_release_json(path: Path, value: dict) -> None:
    """Write new release JSON with LF so Git checkout preserves its byte hashes."""
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def create_release(source: Path, authorization: Path, output: Path,
                   policy: PolicySnapshot, taxonomy: Taxonomy) -> dict:
    """Export a separate write-once revision after validating the full source ledger.

    Args: source is the complete private build; authorization is the recorded owner
        decision; output must not exist; policy/taxonomy are the frozen context.
    Returns: Verified public release metadata. Raises on invalid inputs or existing
        output. Copies source snapshots byte-for-byte; never edits source files.
    """
    if output.exists():
        raise ValueError("choose a new release directory; revisions are never overwritten")
    validate_bank(source)
    bank = FrozenRubricProvider().load(source / "rubric_bank.json", policy, taxonomy)
    revised, changes = revise_bank(bank, read_json(authorization), policy, taxonomy)
    output.mkdir(parents=True)
    shutil.copyfile(source / "rubric_bank.json", output / "original_rubric_bank.json")
    shutil.copyfile(source / "construction_manifest.json", output / "original_construction_manifest.json")
    shutil.copyfile(authorization, output / "authorization.json")
    write_release_json(output / "rubric_bank.json", revised.model_dump(mode="json"))
    write_release_json(output / "release.json", {
        "schema_version": "rrd-description-revision-v1", "status": "description_revision_verified",
        "source_bank_hash": bank.content_hash, "bank_hash": revised.content_hash,
        "changes": changes, "model_calls": 0, "scoring_or_weight_changes": False,
        "scope": "Owner-authorized description correction and preservation of existing weights only.",
        "training_campaign_approved": False, "scientific_validation": False,
        "files_sha256": {name: file_hash(output / name) for name in sorted(RELEASE_FILES)},
    })
    return validate_revision(output, policy, taxonomy)


def main() -> None:
    """Parse explicit source/approval paths or verify a release; propagate errors."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--authorization", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if bool(args.out) != bool(args.source and args.authorization) or (args.verify and (args.source or args.authorization)):
        parser.error("creation requires --source, --authorization and --out; verification accepts only --verify")
    policy = PolicySnapshot.model_validate(read_json(ROOT / "constitution/community_guidelines/policy.json"))
    taxonomy = Taxonomy.model_validate(read_json(ROOT / "constitution/community_guidelines/taxonomy.json"))
    result = (validate_revision(args.verify, policy, taxonomy) if args.verify else
              create_release(args.source, args.authorization, args.out, policy, taxonomy))
    print(json.dumps({key: result[key] for key in ("status", "source_bank_hash", "bank_hash")}, indent=2))


if __name__ == "__main__":
    main()
