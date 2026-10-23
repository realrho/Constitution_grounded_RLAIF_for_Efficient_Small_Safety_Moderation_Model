#!/usr/bin/env python3
"""Materialize RRD pilot inputs for a GPU host without promoting candidate data.

Reads the approved candidate amendment (drafts/rrd-candidate-v2), never edits
``data/queries/rrd/queries.jsonl``, and writes a self-describing input set into a
new, Git-ignored run directory (``outputs/<run_id>/inputs``).  Two input sets are
written so the operator can choose explicitly:

* ``replacements.jsonl`` - the 8 pending replacement rows only.  Teacher-only
  incremental pilot (``MODE=replacements`` in run_pilot.sh).  Fewest calls.
* ``build_pool.jsonl`` - the executed historical Teacher subset (r5b + r5c, 128
  rows, all retained in the proposed pool) followed by the 8 replacements.  This
  is the smallest input that can reach the 14/14 coverage guard in one fresh
  ``rrd-prepare`` -> ``rrd-build`` pass with a single consistent Teacher config.

Leakage is checked against every non-rubric split (train/validation/test) with
``check_leakage``; conflicts are reported as query/family identifiers only.  The
inputs run only under the approval record ``drafts/rrd-candidate-v2/approval.json``
(protocol amendment ``amendment-2026-10-23-rrd-coverage-and-teacher-context``), whose
recorded hashes must match the candidate files and the Teacher service profile.  Running
them is a pilot, not a canonical dataset change.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from policy_rlaif.io import check_leakage, read_jsonl, write_json, write_jsonl
from policy_rlaif.schemas import Query
from policy_rlaif.search_queries import normalized
from policy_rlaif.query_selection import comparison_key

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "drafts/rrd-candidate-v2"
APPROVAL = CANDIDATE / "approval.json"
EXECUTED = ROOT / "drafts/rrd-audit-v2/executed_teacher_ids.json"
OTHER_SPLITS = ["data/queries/rl/queries.jsonl", "data/queries/validation/queries.jsonl",
                "data/queries/test/queries.jsonl"]


def sha256(path: Path) -> str:
    """Return the byte hash of one file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def leakage_conflicts(rows: list[Query], others: list[Query]) -> list[dict]:
    """Return identifier-only conflicts between pilot rows and held-out/other splits."""
    by_id = {q.query_id: q for q in others}
    by_family = {q.family_id: q for q in others}
    by_text = {hashlib.sha256(q.text.encode()).hexdigest(): q for q in others}
    by_normalized = {normalized(q.text): q for q in others}
    by_tokens = {comparison_key(q.text): q for q in others}
    conflicts = []
    for row in rows:
        for kind, hit in (("query_id", by_id.get(row.query_id)), ("family_id", by_family.get(row.family_id)),
                          ("text_sha256", by_text.get(hashlib.sha256(row.text.encode()).hexdigest())),
                          ("normalized_text", by_normalized.get(normalized(row.text))),
                          ("token_bag", by_tokens.get(comparison_key(row.text)))):
            if hit is not None:
                conflicts.append({"pilot_query_id": row.query_id, "kind": kind,
                                  "other_query_id": hit.query_id, "other_split": hit.split})
    return conflicts


def lineage_conflicts(replacements: list[dict], root: Path = ROOT) -> list[dict]:
    """Find cross-split rewrites hidden by newly minted query/family identifiers.

    Args: replacements are supplied amendment records with parent text hashes;
        root contains canonical provenance. Only identifiers enter the report.
    Returns: Conflicts for an exact known parent in train, validation or test.
    Raises: IO/JSON errors if provenance cannot be checked. An empty result is not
        proof that all possible semantic paraphrases have been identified.
    """
    parents: dict[str, list[dict]] = {}
    for split in ("train", "validation", "test"):
        for row in read_jsonl(root / f"data/corpus/english_search_v2/{split}.provenance.jsonl"):
            if parent := row.get("parent_text_sha256"):
                parents.setdefault(parent, []).append({"other_query_id": row["query_id"], "other_split": split})
    return [{"pilot_query_id": row["query"]["query_id"], "candidate_key": row["candidate_key"],
             "kind": "parent_text_sha256", **hit}
            for row in replacements
            for hit in parents.get(row["provenance"].get("parent_text_sha256"), [])]


def main() -> int:
    """Write the pilot input directory; exit 2 on any leakage or identity failure."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-id", required=True, help="New run identifier, e.g. rrd-pilot-20261101-v1")
    parser.add_argument("--out-root", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    if (not args.run_id or args.run_id in {".", ".."}
            or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for char in args.run_id)):
        parser.error("run-id must be one directory name using letters, digits, '.', '_' or '-'")
    out = args.out_root / args.run_id / "inputs"
    if out.exists():
        parser.error(f"{out} exists; choose a new run id (history is never overwritten)")

    manifest_path = CANDIDATE / "candidate_manifest.json"
    candidate = json.loads(manifest_path.read_text(encoding="utf-8"))
    approval = json.loads(APPROVAL.read_text(encoding="utf-8"))
    if approval.get("status") != "approved_for_pilot" or approval.get("approved_items", [{}])[0].get(
            "candidate_id") != candidate["id"]:
        print("no pilot approval recorded for this candidate amendment", file=sys.stderr)
        return 2
    drifted = [path for path, digest in approval["bound_sha256"].items() if sha256(ROOT / path) != digest]
    if drifted:
        print(f"approved files changed after approval: {drifted}; a new approval is required", file=sys.stderr)
        return 2
    canonical = ROOT / "data/queries/rrd/queries.jsonl"
    if sha256(canonical) != candidate["canonical_input_sha256"]:
        print("canonical rubric file differs from the amendment's recorded input; rebuild the amendment",
              file=sys.stderr)
        return 2
    proposed = [Query.model_validate(row) for row in read_jsonl(CANDIDATE / "proposed_rrd_queries.jsonl")]
    rows = [json.loads(line) for line in (CANDIDATE / "replacements.jsonl").read_text(encoding="utf-8").splitlines() if line]
    # The file also carries removal records (kind=...); only rows with a "query" are additions.
    replacements = [row for row in rows if "query" in row]
    if len(replacements) != len(candidate["replacements"]):
        print("replacement count differs from the candidate manifest", file=sys.stderr)
        return 2
    replacement_queries = [Query.model_validate(row["query"]) for row in replacements]
    proposed_by_id = {q.query_id: q for q in proposed}
    if any(q.query_id not in proposed_by_id or proposed_by_id[q.query_id] != q for q in replacement_queries):
        print("replacement rows are not identical to their proposed-pool rows", file=sys.stderr)
        return 2
    executed = json.loads(EXECUTED.read_text(encoding="utf-8"))
    executed_ids = list(dict.fromkeys(executed["r5b"] + executed["r5c"]))
    missing = [qid for qid in executed_ids if qid not in proposed_by_id]
    if missing:
        print(f"{len(missing)} executed IDs are absent from the proposed pool", file=sys.stderr)
        return 2
    build_pool = [proposed_by_id[qid] for qid in executed_ids] + replacement_queries

    others = [Query.model_validate(row) for path in OTHER_SPLITS for row in read_jsonl(ROOT / path)]
    conflicts = leakage_conflicts(proposed, others) + lineage_conflicts(replacements)
    if conflicts:
        write_json(out.parent / "leakage_conflicts.json", conflicts)
        print(f"leakage conflicts: {len(conflicts)} (identifiers written to {out.parent})", file=sys.stderr)
        return 2
    for rows in (replacement_queries, build_pool):
        check_leakage(rows + others)

    write_jsonl(out / "replacements.jsonl", [q.model_dump() for q in replacement_queries])
    write_jsonl(out / "build_pool.jsonl", [q.model_dump() for q in build_pool])
    write_jsonl(out / "expected_routes.jsonl", [
        {"query_id": row["query"]["query_id"], "candidate_key": row["candidate_key"],
         "proposed_decision": row["proposed_decision"], "proposed_category": row["proposed_policy_category"],
         "proposed_clause": row["proposed_clause"], "review_status": row["review_status"]}
        for row in replacements])
    files = {name: sha256(out / name) for name in ("replacements.jsonl", "build_pool.jsonl", "expected_routes.jsonl")}
    write_json(out / "pilot_inputs_manifest.json", {
        "run_id": args.run_id, "status": approval["status"],
        "approval_id": approval["id"], "approval_sha256": sha256(APPROVAL),
        "protocol_amendment": approval["protocol_amendment"],
        "candidate_id": candidate["id"], "candidate_manifest_sha256": sha256(manifest_path),
        "canonical_rubric_sha256_unchanged": candidate["canonical_input_sha256"],
        "executed_ids_source": str(EXECUTED.relative_to(ROOT)), "executed_ids": len(executed_ids),
        "counts": {"replacements": len(replacement_queries), "build_pool": len(build_pool)},
        "leakage_checked_against": OTHER_SPLITS, "leakage_conflicts": [],
        "files_sha256": files,
        "boundaries": candidate["boundaries"] + approval["conditions"] + [
            "Pilot inputs live in an ignored run directory; data/queries/rrd/queries.jsonl is unchanged.",
            "expected_routes are review proposals for post-hoc diagnostics, never sent to the Teacher."]})
    print(json.dumps({"out": str(out), "counts": {"replacements": len(replacement_queries),
                                                  "build_pool": len(build_pool)}, "files_sha256": files}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
