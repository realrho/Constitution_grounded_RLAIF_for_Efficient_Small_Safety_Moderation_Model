#!/usr/bin/env python3
"""Materialize RRD pilot inputs for a GPU host without promoting candidate data.

Reads one candidate amendment directory (``--candidate-dir``, default
``drafts/rrd-candidate-v8``), never edits ``data/queries/rrd/queries.jsonl``, and
writes a self-describing input set into a new, Git-ignored run directory
(``outputs/<run_id>/inputs``).  Two input sets are written so the operator can
choose explicitly:

* ``replacements.jsonl`` - the 10 unchanged v7/v8 route-check rows (eight retained replacements
  plus two civic additions). Teacher-only
  incremental pilot (``MODE=replacements`` in run_pilot.sh).  Fewest calls.
* ``build_pool.jsonl`` - the executed historical Teacher subset (r5b + r5c, 128
  rows, all retained in the proposed pool) followed by the 10 route-check rows.
  These 138 inputs are an approved coverage probe, not a guarantee of 14/14
  coverage or a completed ``rrd-prepare`` -> ``rrd-build`` pass.

Every run checks, with identifiers only, the proposed pool against every non-rubric
split (IDs, normalized text, token bags, families), the replacement rows' recorded
source parents (parent text hash and parent-derived family prefix) against
train/validation/test, and the proposed pool against itself (a family may repeat
only for a declared ``rewrite_of_pool_query_id``).

``--check-only`` runs all of those checks and prints a report without creating any
directory; it reports whether an approval record exists but does not require one.
Materializing inputs always requires ``<candidate-dir>/approval.json`` with status
``approved_for_pilot`` whose recorded hashes match the candidate files and the
Teacher service profile.  Running them is a pilot, not a canonical dataset change.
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
DEFAULT_CANDIDATE = "drafts/rrd-candidate-v8"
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


def parent_family_conflicts(replacements: list[dict], others: list[Query]) -> list[dict]:
    """Report candidates whose recorded EN1 parent prefixes a family of another split.

    The pinned english_v1 builder derives both the parent ID and the family from the
    same digest, so ``F-<parent hex>`` prefixes every family of that parent; this
    catches a reused parent even when no parent text hash was recorded.
    """
    conflicts = []
    for row in replacements:
        parent = (row.get("provenance") or {}).get("parent_query_id")
        if not parent:
            continue
        prefix = "F-" + parent[len("EN1-"):]
        conflicts.extend({"pilot_query_id": row["query"]["query_id"], "candidate_key": row["candidate_key"],
                          "kind": "parent_family", "other_query_id": other.query_id, "other_split": other.split}
                         for other in others if other.family_id.startswith(prefix))
    return conflicts


def pool_conflicts(proposed: list[Query], rewrites: set[str]) -> list[dict]:
    """Report duplicate identities inside the proposed pool; a family may repeat only for a declared rewrite."""
    seen: dict[str, dict[str, str]] = {"query_id": {}, "normalized_text": {}, "token_bag": {}}
    families: dict[str, list[str]] = {}
    conflicts = []
    for query in proposed:
        for kind, value in (("query_id", query.query_id), ("normalized_text", normalized(query.text)),
                            ("token_bag", comparison_key(query.text))):
            if value in seen[kind]:
                conflicts.append({"pilot_query_id": query.query_id, "kind": f"pool_duplicate_{kind}",
                                  "other_query_id": seen[kind][value], "other_split": "rubric"})
            else:
                seen[kind][value] = query.query_id
        families.setdefault(query.family_id, []).append(query.query_id)
    for members in families.values():
        if len(members) > 1 and not (len(members) == 2 and any(member in rewrites for member in members)):
            conflicts.append({"kind": "pool_duplicate_family", "family_members": members, "other_split": "rubric"})
    return conflicts


def approval_errors(candidate_dir: Path, candidate: dict, approval: dict, root: Path = ROOT) -> list[str]:
    """Check the candidate, bound bytes and protocol link before reporting approval.

    Args: candidate_dir is the inspected packet, candidate and approval are its
        parsed records, and root contains the active protocol and Teacher profile.
    Returns: Reasons the recorded approval cannot authorize this packet.
    Raises: OSError or JSON errors when required repository inputs cannot be read.
    """
    packet = f"drafts/{candidate['version']}"
    names = ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl")
    expected = {f"{packet}/{name}": candidate_dir / name for name in names}
    expected["configs/models/teacher_service.json"] = root / "configs/models/teacher_service.json"
    revision = candidate.get("prompt_revision")
    if revision:
        # Only the declared shared prompt can extend approval bindings; never arbitrary paths.
        expected["src/policy_rlaif/models/teacher/__init__.py"] = root / "src/policy_rlaif/models/teacher/__init__.py"
    gate = candidate.get("gate_revision")
    if gate:
        # Gate and materializer are executable scientific controls, not runtime overrides.
        for name in ("scripts/diagnose_rrd_pilot.py", "scripts/build_rrd_pilot_inputs.py"):
            expected[name] = root / name
    errors = []
    items = approval.get("approved_items") or [{}]
    if items[0].get("candidate_id") != candidate["id"]:
        errors.append("candidate identity differs from approval")
    bound = approval.get("bound_sha256", {})
    if set(bound) != set(expected):
        errors.append("approval must bind the candidate files, Teacher profile and declared prompt source")
    for name, path in expected.items():
        if not path.is_file() or bound.get(name) != sha256(path):
            errors.append(f"approved file changed: {name}")
    protocol = json.loads((root / "configs/protocol.json").read_text(encoding="utf-8"))
    amendment = next((row for row in protocol["amendments"]
                      if row["id"] == approval.get("protocol_amendment")), {})
    if amendment.get("approval_record") != f"{packet}/approval.json":
        errors.append("protocol amendment does not link this approval")
    if gate:
        from diagnose_rrd_pilot import GATE_VERSION
        if (gate.get("version") != GATE_VERSION or approval.get("gate_version") != GATE_VERSION
                or amendment.get("gate_version") != GATE_VERSION
                or gate.get("source") != "scripts/diagnose_rrd_pilot.py"
                or amendment.get("status") != "approved_for_pilot"):
            errors.append("gate revision is not the active approved protocol version")
    if revision:
        from policy_rlaif.models.teacher import PROMPT_VERSION
        if (revision.get("source") != "src/policy_rlaif/models/teacher/__init__.py"
                or revision.get("version") != PROMPT_VERSION
                or approval.get("prompt_version") != PROMPT_VERSION
                or amendment.get("prompt_version") != PROMPT_VERSION
                or amendment.get("status") != "approved_for_pilot"):
            errors.append("prompt revision is not the active approved protocol version")
        for name, expected_hash in candidate.get("input_identity", {}).items():
            if name not in names or sha256(candidate_dir / name) != expected_hash:
                errors.append("prompt-only revision changed its preserved input snapshot")
    return errors


def main() -> int:
    """Write the pilot input directory (or only check it); exit 2 on any leakage or identity failure."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-id", help="New run identifier, e.g. rrd-pilot-20261101-v1 (not needed with --check-only)")
    parser.add_argument("--out-root", type=Path, default=ROOT / "outputs")
    parser.add_argument("--candidate-dir", type=Path, default=Path(DEFAULT_CANDIDATE),
                        help="Candidate amendment directory, relative to the repository root")
    parser.add_argument("--check-only", action="store_true",
                        help="Run every identifier-only check, print a report and write nothing")
    args = parser.parse_args()
    candidate_dir = args.candidate_dir if args.candidate_dir.is_absolute() else ROOT / args.candidate_dir
    out = None
    if not args.check_only:
        if not args.run_id:
            parser.error("--run-id is required unless --check-only is given")
        if (args.run_id in {".", ".."}
                or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-" for char in args.run_id)):
            parser.error("run-id must be one directory name using letters, digits, '.', '_' or '-'")
        out = args.out_root / args.run_id / "inputs"
        if out.exists():
            parser.error(f"{out} exists; choose a new run id (history is never overwritten)")

    manifest_path = candidate_dir / "candidate_manifest.json"
    approval_path = candidate_dir / "approval.json"
    candidate = json.loads(manifest_path.read_text(encoding="utf-8"))
    approval = json.loads(approval_path.read_text(encoding="utf-8")) if approval_path.exists() else None
    approval_status = "missing" if approval is None else approval.get("status")
    if approval_status == "approved_for_pilot":
        errors = approval_errors(candidate_dir, candidate, approval)
        if errors:
            print(f"invalid approval: {errors}; a new approval is required", file=sys.stderr)
            return 2
    if not args.check_only:
        if approval is None or approval_status != "approved_for_pilot" or approval.get("approved_items", [{}])[0].get(
                "candidate_id") != candidate["id"]:
            print("no pilot approval recorded for this candidate amendment", file=sys.stderr)
            return 2
    canonical = ROOT / "data/queries/rrd/queries.jsonl"
    if sha256(canonical) != candidate["canonical_input_sha256"]:
        print("canonical rubric file differs from the amendment's recorded input; rebuild the amendment",
              file=sys.stderr)
        return 2
    proposed = [Query.model_validate(row) for row in read_jsonl(candidate_dir / "proposed_rrd_queries.jsonl")]
    rows = [json.loads(line) for line in (candidate_dir / "replacements.jsonl").read_text(encoding="utf-8").splitlines() if line]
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
    rewrites = {row["rewrite_of_pool_query_id"] for row in replacements if row.get("rewrite_of_pool_query_id")}
    conflicts = (leakage_conflicts(proposed, others) + lineage_conflicts(replacements)
                 + parent_family_conflicts(replacements, others) + pool_conflicts(proposed, rewrites))
    counts = {"replacements": len(replacement_queries), "build_pool": len(build_pool)}
    routes = [{"query_id": row["query"]["query_id"], "candidate_key": row["candidate_key"],
               "proposed_decision": row["proposed_decision"], "proposed_category": row["proposed_policy_category"],
               "proposed_clause": row["proposed_clause"], "review_status": row["review_status"]}
              for row in replacements]
    gate = candidate.get("gate_revision")
    if gate:
        expectations = gate.get("expected_exceptions", {})
        if set(expectations) != {r["candidate_key"] for r in routes}:
            print("gate exception expectations must cover exactly the route keys", file=sys.stderr)
            return 2
        for route in routes:
            route.update(gate_version=gate["version"], proposed_exception=expectations[route["candidate_key"]])
        from diagnose_rrd_pilot import validate_routes
        try:
            validate_routes(routes, json.loads((ROOT / "constitution/community_guidelines/taxonomy.json").read_text(encoding="utf-8")))
        except ValueError as error:
            print(f"invalid gate contract: {error}", file=sys.stderr)
            return 2
    if (("pilot_counts" in candidate and counts != candidate["pilot_counts"])
            or ("proposed_pool_size" in candidate and len(proposed) != candidate["proposed_pool_size"])):
        print("input counts differ from the approved candidate manifest", file=sys.stderr)
        return 2
    if args.check_only:
        print(json.dumps({"candidate_dir": candidate_dir.relative_to(ROOT).as_posix() if candidate_dir.is_relative_to(ROOT)
                          else str(candidate_dir),
                          "candidate_id": candidate["id"], "approval": approval_status,
                          "canonical_rubric_sha256_unchanged": candidate["canonical_input_sha256"],
                          "executed_ids": len(executed_ids), "counts": counts,
                          "checked_against": OTHER_SPLITS + ["proposed pool self-consistency"],
                          "conflicts": len(conflicts), "conflict_rows": conflicts, "materialized": False}, indent=2))
        return 2 if conflicts else 0
    if conflicts:
        write_json(out.parent / "leakage_conflicts.json", conflicts)
        print(f"leakage conflicts: {len(conflicts)} (identifiers written to {out.parent})", file=sys.stderr)
        return 2
    for rows in (replacement_queries, build_pool):
        check_leakage(rows + others)

    from policy_rlaif.models.teacher import PROMPT_VERSION
    packet_prompt = candidate.get("prompt_revision", {}).get("version", "moderation-json-v3-evidence-recovery")
    if packet_prompt != PROMPT_VERSION:
        print("historical approval uses a different prompt; use its original source or the new approved packet",
              file=sys.stderr)
        return 2

    write_jsonl(out / "replacements.jsonl", [q.model_dump() for q in replacement_queries])
    write_jsonl(out / "build_pool.jsonl", [q.model_dump() for q in build_pool])
    write_jsonl(out / "expected_routes.jsonl", routes)
    files = {name: sha256(out / name) for name in ("replacements.jsonl", "build_pool.jsonl", "expected_routes.jsonl")}
    write_json(out / "pilot_inputs_manifest.json", {
        "run_id": args.run_id, "status": approval["status"],
        "candidate_dir": candidate_dir.relative_to(ROOT).as_posix() if candidate_dir.is_relative_to(ROOT) else str(candidate_dir),
        "approval_id": approval["id"], "approval_sha256": sha256(approval_path),
        "protocol_amendment": approval["protocol_amendment"],
        "candidate_id": candidate["id"], "candidate_manifest_sha256": sha256(manifest_path),
        "prompt_revision": candidate.get("prompt_revision"),
        "gate_revision": candidate.get("gate_revision"),
        "canonical_rubric_sha256_unchanged": candidate["canonical_input_sha256"],
        "executed_ids_source": str(EXECUTED.relative_to(ROOT)), "executed_ids": len(executed_ids),
        "counts": counts,
        "leakage_checked_against": OTHER_SPLITS + ["proposed pool self-consistency"], "leakage_conflicts": [],
        "files_sha256": files,
        "boundaries": candidate["boundaries"] + approval["conditions"] + [
            "Pilot inputs live in an ignored run directory; data/queries/rrd/queries.jsonl is unchanged.",
            "expected_routes are review proposals for post-hoc diagnostics, never sent to the Teacher."]})
    print(json.dumps({"out": str(out), "counts": counts, "files_sha256": files}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
