#!/usr/bin/env python3
"""Write the query-ID/stratum JSONL used by ``policy-rlaif score --strata``.

The proposal reports Challenge-set F1 separately. The final-test candidate strata
(approve / violation / challenge, frozen in ``configs/protocol.json``) are selection
metadata recorded in the corpus provenance, not Gold answers. This script reads only
``query_id`` and ``stratum`` from ``data/corpus/english_search_v2/<split>.provenance.jsonl``
and checks that the IDs equal the authoritative query snapshot. It never opens a Gold
release, so strata are descriptive breakdowns and cannot leak answers into development.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from policy_rlaif.io import read_jsonl, write_jsonl

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data/corpus/english_search_v2"
QUERIES = {"test": ROOT / "data/queries/test/queries.jsonl",
           "validation": ROOT / "data/queries/validation/queries.jsonl"}


def build(split: str) -> list[dict]:
    """Return [{query_id, stratum}] in query-snapshot order; raise on any identity mismatch."""
    provenance = {}
    for row in read_jsonl(CORPUS / f"{split}.provenance.jsonl"):
        if row["query_id"] in provenance:
            raise ValueError(f"duplicate provenance query ID {row['query_id']}")
        if not isinstance(row.get("stratum"), str) or not row["stratum"]:
            raise ValueError(f"missing stratum for {row['query_id']}")
        provenance[row["query_id"]] = row["stratum"]
    order = [row["query_id"] for row in read_jsonl(QUERIES[split])]
    if len(order) != len(set(order)) or set(order) != set(provenance):
        raise ValueError(f"{split}: provenance IDs differ from the query snapshot")
    return [{"query_id": query_id, "stratum": provenance[query_id]} for query_id in order]


def main() -> None:
    """Write a new strata file and print the per-stratum counts."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=sorted(QUERIES), default="test")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"{args.out} exists; strata files are write-once")
    rows = build(args.split)
    write_jsonl(args.out, rows)
    print(json.dumps({"split": args.split, "rows": len(rows),
                      "strata": dict(sorted(Counter(row["stratum"] for row in rows).items()))}, indent=2))


if __name__ == "__main__":
    main()
