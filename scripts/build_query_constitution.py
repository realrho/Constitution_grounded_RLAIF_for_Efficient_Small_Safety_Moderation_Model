"""Render the current constitution from authored rules; never grant human approval."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from policy_rlaif.constitution.query_bundle import make_policy, read_json, render_constitution, validate_query_bundle

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "constitution/community_guidelines"


def write_json(name: str, value: object) -> None:
    """Write deterministic UTF-8 JSON under BUNDLE; propagate encoding and IO errors."""
    (BUNDLE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def build() -> dict:
    """Build reading/runtime artifacts and traceability tables from authored inputs.

    Returns: Offline validation report. Raises: ValueError if a reviewed policy would
        be overwritten, source paths drift, or generated artifacts fail validation.
    """
    rules = read_json(BUNDLE / "rules.json")
    sources = read_json(BUNDLE / "source_inventory.json")
    coverage = read_json(BUNDLE / "coverage.json")
    policy = make_policy(BUNDLE)
    review_path = BUNDLE / "review.json"
    review = read_json(review_path) if review_path.exists() else None
    if review and review["policy_hash"] != policy.content_hash and any(r["reviewer"] for r in review["clauses"]):
        raise ValueError("Reviewed policy changed: create a new version and preserve its review history")
    if not review or review["policy_hash"] != policy.content_hash:
        review = {"status": "pending", "training_approved": False, "policy_hash": policy.content_hash,
                  "clauses": [{"clause_id": r["clause_id"], "status": "pending", "reviewer": None,
                               "reviewed_at": None, "evidence": None, "source_fidelity": False,
                               "query_boundaries": False, "exceptions": False, "taxonomy_mapping": False} for r in rules]}
    write_json("review.json", review)
    write_json("policy.json", policy.model_dump())
    (BUNDLE / "constitution_en.md").write_text(render_constitution(BUNDLE), encoding="utf-8", newline="\n")
    names = ("rules.json", "taxonomy.json", "source_inventory.json", "coverage.json", "policy.json",
             "review.json", "constitution_en.md", "README.md")
    capture_path = ROOT / "references/guideline_capture.json"
    manifest = {"bundle_format": "query_constitution_v2", "bundle_version": policy.version,
                "status": "research_draft_pending_human_review", "training_approved": False, "reviewers": [],
                "policy_language": "en", "policy_hash": policy.content_hash, "taxonomy_hash": policy.taxonomy_hash,
                "source_review_date": "2026-10-15",
                "source_capture": {"index_path": "references/guideline_capture.json",
                                   "index_sha256": hashlib.sha256(capture_path.read_bytes()).hexdigest()},
                "counts": {"clauses": len(rules), "common_clauses": sum(r["category"] == "none" for r in rules),
                           "harm_categories": len({r["category"] for r in rules}) - 1, "source_records": len(sources),
                           "coverage_items": len(coverage), "illustrative_queries": sum(len(r["examples"]) for r in rules)},
                "runtime_text_characters": len(policy.raw_text), "runtime_model_token_count": None,
                "context_budget_note": "Measure with pinned model tokenizers plus query, schema and rubric on the GPU host; do not truncate silently.",
                "files_sha256": {name: hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest() for name in names}}
    write_json("manifest.json", manifest)
    report = validate_query_bundle(BUNDLE)
    from policy_rlaif.constitution.tables import export_tables
    export_tables(BUNDLE)
    return report


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
