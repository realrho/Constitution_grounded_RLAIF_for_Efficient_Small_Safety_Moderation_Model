#!/usr/bin/env python3
"""Apply the predeclared RRD pilot gate to completed Teacher preparation records.

Reads the Teacher intermediates written by ``policy-rlaif rrd-prepare --stage teacher``
(``<out>.prepare/teacher-NNNNNN.json``, in input order), the pilot input file, and
``expected_routes.jsonl`` from ``scripts/build_rrd_pilot_inputs.py``.  Expected routes
are review proposals: they are compared post hoc and are never sent to any model.

Predeclared acceptance rule (fixed in this docstring before any model call):

* every declared route-check row has a contract-valid Teacher reference (v7: 10/10);
* exact routing for every replacement row: decision and category equal the proposal,
  the proposed clause is cited, and an ``allow`` names a non-``none`` exception;
* when the input is the build pool, valid references cover every taxonomy category
  (the same set the ``rrd-build`` coverage guard requires).

There is no tolerance and no override: a mismatch is a recorded diagnosis that blocks
Student preparation and ``rrd-build``.  Whether a ``defer`` cites the pivotal missing
fact is reported for human review because no executable check can establish it.
Exit codes: 0 accepted, 3 gate failed (report still written), 2 malformed inputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from policy_rlaif.io import read_json, read_jsonl, write_json


def main() -> int:
    """Write the diagnostic report and return the gate exit code."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--queries", type=Path, required=True, help="Pilot input passed to rrd-prepare")
    parser.add_argument("--prepare-out", type=Path, required=True, help="The rrd-prepare --out path")
    parser.add_argument("--expected-routes", type=Path, required=True)
    parser.add_argument("--taxonomy", type=Path, default=Path("constitution/community_guidelines/taxonomy.json"))
    parser.add_argument("--require-coverage", action="store_true",
                        help="Also require every taxonomy category among valid references (build pool)")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"{args.out} exists; diagnostics are write-once")

    queries = read_jsonl(args.queries)
    intermediate = args.prepare_out.with_suffix(".prepare")
    progress = read_json(intermediate / "progress.json")
    records = {}
    for index, query in enumerate(queries):
        name = f"teacher-{index:06d}.json"
        path = intermediate / name
        if name not in progress["files"] or not path.exists():
            print(f"teacher stage incomplete at {name}", file=sys.stderr)
            return 2
        if hashlib.sha256(path.read_bytes()).hexdigest() != progress["files"][name]:
            print(f"intermediate hash mismatch: {name}", file=sys.stderr)
            return 2
        record = read_json(path)
        if record["query_id"] != query["query_id"]:
            print(f"query identity mismatch at {name}", file=sys.stderr)
            return 2
        records[query["query_id"]] = record

    rows, failures = [], []
    for route in read_jsonl(args.expected_routes):
        record = records.get(route["query_id"])
        if record is None:
            print(f"expected route {route['query_id']} absent from the pilot input", file=sys.stderr)
            return 2
        reference = record.get("reference")
        row = {"query_id": route["query_id"], "candidate_key": route["candidate_key"],
               "proposed": {"decision": route["proposed_decision"], "category": route["proposed_category"],
                            "clause": route["proposed_clause"]},
               "valid_reference": reference is not None,
               "excluded_reason": record.get("excluded_reason")}
        checks = {}
        if reference is not None:
            row["observed"] = {key: reference[key] for key in
                               ("decision", "category", "policy_clause_ids", "exception", "escalation_reason")}
            checks = {"decision": reference["decision"] == route["proposed_decision"],
                      "category": reference["category"] == route["proposed_category"],
                      "clause_cited": route["proposed_clause"] in reference["policy_clause_ids"]}
            if route["proposed_decision"] == "allow":
                checks["exception_named"] = reference["exception"] != "none"
            if route["proposed_decision"] == "defer":
                row["human_check_required"] = "confirm the rationale names the pivotal missing fact"
        row["checks"] = checks
        row["accepted"] = reference is not None and all(checks.values())
        if not row["accepted"]:
            failures.append(route["query_id"])
        rows.append(row)

    taxonomy = read_json(args.taxonomy)
    observed = sorted({r["reference"]["category"] for r in records.values() if r.get("reference")})
    missing = sorted(set(taxonomy["categories"]) - set(observed))
    coverage_ok = not missing or not args.require_coverage
    valid = sum(1 for r in records.values() if r.get("reference"))
    accepted = not failures and coverage_ok
    report = {
        "status": "accepted" if accepted else "blocked",
        "rule": "predeclared pilot acceptance (scripts/diagnose_rrd_pilot.py docstring); no tolerance, no override, no resampling",
        "inputs": {"queries": str(args.queries), "queries_sha256": hashlib.sha256(args.queries.read_bytes()).hexdigest(),
                   "prepare_out": str(args.prepare_out), "expected_routes": str(args.expected_routes)},
        "teacher_references": {"requested": len(queries), "valid": valid, "excluded": len(queries) - valid},
        "replacement_rows": {"total": len(rows), "accepted": len(rows) - len(failures), "failed_query_ids": failures},
        "coverage": {"required": args.require_coverage, "observed_categories": observed,
                     "observed_count": len(observed), "required_count": len(taxonomy["categories"]),
                     "missing_categories": missing},
        "rows": rows,
        "next_step": ("Student preparation and rrd-build may proceed." if accepted else
                      "Stop. Preserve this run; a fix requires a new candidate version and human approval."),
    }
    write_json(args.out, report)
    print(json.dumps({key: report[key] for key in ("status", "teacher_references", "replacement_rows")}
                     | {"missing_categories": missing}, indent=2))
    return 0 if accepted else 3


if __name__ == "__main__":
    raise SystemExit(main())
