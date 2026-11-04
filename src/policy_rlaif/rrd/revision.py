"""Auditable description-only revisions of an immutable RRD pilot bank."""
from __future__ import annotations

import hashlib
from pathlib import Path

from ..io import read_json
from ..rewards import FrozenRubricProvider
from ..schemas import PolicySnapshot, RubricBank, Taxonomy, digest
from .catalog import evaluator_catalog

TARGETS = frozenset({"severity.v1", "clause.v1", "evidence.v1"})
RELEASE_FILES = frozenset({"original_rubric_bank.json", "rubric_bank.json",
                           "authorization.json", "original_construction_manifest.json"})


def file_hash(path: Path) -> str:
    """Return a file's SHA-256 with bounded memory; propagate filesystem errors."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def revise_bank(source: RubricBank, authorization: dict, policy: PolicySnapshot,
                taxonomy: Taxonomy) -> tuple[RubricBank, list[dict]]:
    """Bind exactly three approved descriptions to existing catalog semantics.

    Args: source is the preserved bank; authorization binds its content hash and
        a new version; policy and taxonomy are its unchanged executable context.
    Returns: A new content-addressed bank and before/after description records.
    Raises: ValueError for missing approval, wrong lineage, or unexpected targets.
        Scoring functions, weights, IDs and original provenance are never replaced.
    """
    FrozenRubricProvider().validate(source, policy, taxonomy)
    if (authorization.get("status") != "approved_description_revision"
            or authorization.get("source_bank_hash") != source.content_hash
            or set(authorization.get("evaluator_ids", [])) != TARGETS
            or authorization.get("preserve_scores_and_weights") is not True):
        raise ValueError("description revision requires matching scoped authorization")
    version = authorization.get("release_version")
    if not isinstance(version, str) or not version or version == source.version:
        raise ValueError("description revision requires a new version")
    if "description_revision" in source.provenance:
        raise ValueError("revise the original pilot, not an already revised bank")
    catalog = evaluator_catalog(policy, taxonomy)
    value, changes = source.model_dump(exclude={"content_hash"}), []
    selected = [r for r in value["rubrics"] if r["evaluator_id"] in TARGETS]
    if len(selected) != 3 or {r["evaluator_id"] for r in selected} != TARGETS:
        raise ValueError("source must contain exactly one of each approved evaluator")
    for rubric in selected:
        description = catalog[rubric["evaluator_id"]].description
        if rubric["criterion"] == description:
            raise ValueError("source description is already canonical")
        changes.append({"rubric_id": rubric["rubric_id"], "evaluator_id": rubric["evaluator_id"],
                        "before": rubric["criterion"], "after": description})
        rubric["criterion"] = description
    value["version"] = version
    # Keep proposal-derived IDs stable so all original score columns remain aligned.
    value["provenance"]["description_revision"] = {
        "source_bank_hash": source.content_hash, "authorization_hash": digest(authorization),
        "method": "approved_catalog_description_binding_v1", "changes": changes,
        "new_model_calls": 0, "scores_and_weights_changed": False,
    }
    revised = RubricBank.model_validate(value)
    return FrozenRubricProvider().validate(revised, policy, taxonomy), changes


def validate_revision(directory: Path, policy: PolicySnapshot, taxonomy: Taxonomy) -> dict:
    """Verify revision bytes, source lineage and the exact permitted field changes.

    Args: directory contains the public revision and preserved source snapshots.
    Returns: The verified release manifest. Raises ValueError for tampering,
        unauthorized changes or an incomplete/non-real source; IO errors propagate.
        This checks artifact identity, not GPU execution or research performance.
    """
    manifest = read_json(directory / "release.json")
    hashes = manifest.get("files_sha256", {})
    if set(hashes) != RELEASE_FILES or manifest.get("status") != "description_revision_verified":
        raise ValueError("incomplete description revision manifest")
    if (manifest.get("model_calls") != 0 or manifest.get("scoring_or_weight_changes") is not False
            or manifest.get("training_campaign_approved") is not False
            or manifest.get("scientific_validation") is not False):
        raise ValueError("description correction cannot certify new execution or campaign approval")
    for name, expected in hashes.items():
        if file_hash(directory / name) != expected:
            raise ValueError(f"revision file hash mismatch: {name}")
    provider = FrozenRubricProvider()
    source = provider.load(directory / "original_rubric_bank.json", policy, taxonomy)
    revised = provider.load(directory / "rubric_bank.json", policy, taxonomy)
    original = read_json(directory / "original_construction_manifest.json")
    if (original.get("status") != "complete" or original.get("is_fixture") is not False
            or source.is_fixture or source.rubric_source != "rrd"
            or source.provenance.get("is_mock") is not False
            or original.get("bank_hash") != source.content_hash
            or original.get("files_sha256", {}).get("rubric_bank.json")
            != hashes["original_rubric_bank.json"]):
        raise ValueError("revision source is not the preserved complete real bank")
    expected, changes = revise_bank(source, read_json(directory / "authorization.json"), policy, taxonomy)
    if revised.model_dump() != expected.model_dump():
        raise ValueError("revision changes fields outside the approved descriptions and lineage")
    if (manifest.get("source_bank_hash") != source.content_hash
            or manifest.get("bank_hash") != revised.content_hash
            or manifest.get("changes") != changes):
        raise ValueError("revision manifest identity mismatch")
    return manifest
