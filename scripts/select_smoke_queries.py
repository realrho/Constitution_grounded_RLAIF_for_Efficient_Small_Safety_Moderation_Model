"""Select 16 unlabeled validation inputs spanning source/style and long real requests."""
import argparse
from pathlib import Path

from policy_rlaif.experiment import load_queries
from policy_rlaif.io import read_jsonl, write_json, write_jsonl
from policy_rlaif.pipeline import file_hash

ROOT = Path(__file__).resolve().parents[1]


def select(queries, provenance) -> list:
    """Return deterministic source/style representatives plus longest unused queries.

    Args: queries: Full validation Queries; provenance: Aligned source metadata.
    Returns: Sixteen unchanged Query objects, without source labels or answers.
    Raises: ValueError for missing/incorrect provenance, split or coverage.
    """
    origins = {row["query_id"]: row for row in provenance}
    if len(queries) != 1000 or set(origins) != {q.query_id for q in queries} or any(q.split != "validation" for q in queries):
        raise ValueError("smoke selection requires the aligned 1,000-query validation release")
    groups = {}
    for query in sorted(queries, key=lambda q: (-len(q.text), q.query_id)):
        origin = origins[query.query_id]
        groups.setdefault((origin["source"], origin["query_style"]), query)
    if len(groups) != 12:
        raise ValueError("expected four sources and three input styles")
    chosen = list(groups.values())
    ids = {q.query_id for q in chosen}
    chosen.extend(sorted((q for q in queries if q.query_id not in ids), key=lambda q: (-len(q.text), q.query_id))[:4])
    return sorted(chosen, key=lambda q: q.query_id)


def main() -> None:
    """Write a new inference-only subset and identity manifest; no model calls or labels."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = ROOT / "data/queries/validation/queries.jsonl"
    chosen = select(load_queries(source), read_jsonl(ROOT / "data/corpus/english_search_v2/validation.provenance.jsonl"))
    if args.out.exists():
        raise ValueError("choose a new smoke subset directory")
    write_jsonl(args.out / "queries.jsonl", chosen)
    write_json(args.out / "manifest.json", {"purpose": "unlabeled_inference_smoke_only", "count": len(chosen),
        "source_sha256": file_hash(source), "queries_sha256": file_hash(args.out / "queries.jsonl"),
        "query_ids": [q.query_id for q in chosen],
        "selection": "longest input per source/style plus four longest unused; not quality/prevalence evidence"})
    print(f"Selected {len(chosen)} validation inputs; use full real policy prompts during inference.")


if __name__ == "__main__":
    main()
