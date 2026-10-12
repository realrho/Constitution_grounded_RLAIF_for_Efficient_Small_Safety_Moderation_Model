"""Validate policy provenance and cross-file consistency without model inference."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from policy_rlaif.schemas import PolicySnapshot, Taxonomy, digest

BUNDLE = Path(__file__).resolve().parents[3] / "constitution/community_guidelines/research_v1"


def validate_bundle(directory: Path = BUNDLE, *, require_approved: bool = False) -> dict:
    """Check hashes, source joins, scope and the release state.

    Args: directory: Policy bundle directory. require_approved: Also require recorded
        human approval for a training release; draft validation alone does not grant it.
    Returns: A compact count/status report.
    Raises: ValueError on inconsistent artifacts or absent required approval; IO and
        Pydantic errors propagate. No GPU, network, or hidden judge is invoked.
    """
    def read(name: str):
        """Read one local UTF-8 JSON artifact; propagate decoding and IO errors."""
        return json.loads((directory / name).read_text(encoding="utf-8"))

    manifest = read("manifest.json")
    for name, expected in manifest["files_sha256"].items():
        if Path(name).name != name:
            raise ValueError("manifest file must be a basename")
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"artifact changed without rebuilding: {name}")
    english_files = ("rules.json", "policy.json", "taxonomy.json", "source_inventory.json",
                     "crosswalk.json", "exceptions.json", "source_audit.json", "constitution_en.md")
    if manifest.get("policy_language") != "en" or not {*english_files, "translations_en.json"} <= set(manifest["files_sha256"]):
        raise ValueError("English policy artifacts must be declared and hashed")
    # Korean originals belong only in the translation record, never in default policy inputs.
    for name in english_files:
        content = json.dumps(read(name), ensure_ascii=False) if name.endswith(".json") else (directory / name).read_text(encoding="utf-8")
        if re.search(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]", content):
            raise ValueError(f"Untranslated Korean text in English policy artifact: {name}")
    translations = read("translations_en.json")
    if translations["source_workbook_sha256"] != manifest["workbook_sha256"]:
        raise ValueError("translation provenance does not match the source workbook")
    policy = PolicySnapshot.model_validate(read("policy.json"))
    taxonomy = Taxonomy.model_validate(read("taxonomy.json"))
    if policy.content_hash != manifest["policy_hash"] or digest(taxonomy) != manifest["taxonomy_hash"] or policy.taxonomy_hash != digest(taxonomy):
        raise ValueError("policy/taxonomy/manifest hash mismatch")
    rules = read("rules.json")
    snapshot_rules = [{"clause_id": clause.clause_id, "group_id": clause.metadata["group_id"],
                       "category": clause.category, "text": clause.text, "exceptions": clause.exceptions,
                       "title_en": clause.metadata["title_en"], "rationale_en": clause.metadata["rationale_en"]}
                      for clause in policy.clauses]
    if rules != snapshot_rules or policy.version != manifest["bundle_version"]:
        raise ValueError("authored rules and generated policy snapshot disagree")
    inventory, crosswalk, exceptions = read("source_inventory.json"), read("crosswalk.json"), read("exceptions.json")
    source_ids = {row["source_id"] for row in inventory}
    if len(source_ids) != len(inventory):
        raise ValueError("duplicate source identity")
    covered = set()
    for clause in policy.clauses:
        if clause.category not in taxonomy.categories or not set(clause.exceptions) <= set(taxonomy.exceptions):
            raise ValueError("unknown clause vocabulary")
        if not set(clause.metadata["source_ids"]) <= source_ids:
            raise ValueError("untraceable clause")
        if not clause.clause_id.startswith("RP-") or clause.metadata["identifier_kind"] != "research_authored_not_official":
            raise ValueError("research identifiers must not masquerade as official IDs")
        covered.add(clause.category)
    if covered != set(taxonomy.categories):
        raise ValueError("uncovered taxonomy category")
    clause_ids = {c.clause_id for c in policy.clauses}
    for group in crosswalk:
        if group["role"] == "core_harm" and group["clause_id"] not in clause_ids:
            raise ValueError("missing group clause")
        if not set(group["primary_source_ids"] + group["secondary_source_ids"]) <= source_ids:
            raise ValueError("untraceable group source")
        if group["role"] != "core_harm" and (group["category"] is not None or group["clause_id"] is not None):
            raise ValueError("extension/framework must not become a core harm label")
    keys = {(r["group_id"], r["platform"], r["type"]) for r in exceptions}
    if len(keys) != len(exceptions) or len(exceptions) != len(crosswalk) * 3 * 2:
        raise ValueError("incomplete or duplicate exception matrix")
    roles = dict(Counter(r["role"] for r in inventory))
    if roles != manifest["counts"]["roles"] or len(inventory) != manifest["counts"]["source_records"]:
        raise ValueError("inventory counts do not reconcile")
    search = [r for r in inventory if r["role"] == "query_scope_reference"]
    if len(search) != 1 or search[0]["source_id"] != "SRC-X006":
        raise ValueError("missing explicit search-scope reference")
    if require_approved and (not manifest["training_approved"] or not manifest["reviewers"] or manifest["status"] != "approved_frozen"):
        raise ValueError("Research draft: source and query-adaptation human review is pending")
    if require_approved:
        if "review.json" not in manifest["files_sha256"]:
            raise ValueError("approved constitution requires a hashed human review record")
        review = read("review.json")
        scope = ("source_full_text", "english_translation", "taxonomy_mapping", "exceptions", "query_adaptation")
        records = review["clauses"]
        if (review.get("policy_hash") != policy.content_hash or review.get("status") != "approved"
                or review.get("training_approved") is not True or len(records) != len(clause_ids)
                or {record["clause_id"] for record in records} != clause_ids):
            raise ValueError("human review does not cover this constitution")
        for record in records:
            if (record.get("status") != "approved" or record.get("reviewer") not in manifest["reviewers"]
                    or not record.get("reviewed_at") or not record.get("evidence")
                    or any(record.get(field) is not True for field in scope)):
                raise ValueError("human review is incomplete for a constitution clause")
    return {"status": manifest["status"], "training_approved": manifest["training_approved"],
            "policy_hash": policy.content_hash, **manifest["counts"]}
