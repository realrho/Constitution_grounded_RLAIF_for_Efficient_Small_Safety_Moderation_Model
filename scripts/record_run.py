"""Register one finished arm/model/seed result under results/runs/ with byte-verified metadata.

Trained arms (B2-1, B2-2, B3, B3p, B4, B4_no_dynamic) bind the scores to the training
lock, the materialized inputs and the validation selection record. Evaluation-only arms
(B0 base Student, B1 public guards, B5 fixed Teacher) are stored under seed "fixed".
The record copies each score file, its SHA-256, headline metrics (binary F1, accuracy,
invalid rate, ...), denominators, scoring exclusions and measured costs, then appends
results/index.jsonl. Existing records are never overwritten.
"""
import argparse
from pathlib import Path

from policy_rlaif.campaign import dumps
from policy_rlaif.results_registry import record_run

ROOT = Path(__file__).resolve().parents[1]


def pairs(items, name):
    """Parse SPLIT=PATH options into a dict."""
    out = {}
    for item in items or []:
        split, _, path = item.partition("=")
        if split not in {"validation", "test"} or not path or split in out:
            raise ValueError(f"malformed or duplicate {name} {item}")
        out[split] = Path(path)
    return out


def main() -> None:
    """Write one run record and print its directory and headline metrics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--seed", type=int, help="Training seed; omit for B0/B1/B5")
    parser.add_argument("--score", action="append", required=True, metavar="SPLIT=PATH")
    parser.add_argument("--predictions", action="append", metavar="SPLIT=PATH",
                        help="Inference JSONL scored by --score (needed for paired comparisons)")
    parser.add_argument("--run", type=Path, help="train-external output directory")
    parser.add_argument("--inputs", type=Path, help="campaign.py materialize output directory")
    parser.add_argument("--selection-record", type=Path)
    parser.add_argument("--accounting", type=Path, help="Optional aggregate_costs accounting JSON")
    args = parser.parse_args()
    try:
        record = record_run(ROOT, args.arm, args.seed, scores=pairs(args.score, "--score"),
                            predictions=pairs(args.predictions, "--predictions"), run=args.run,
                            inputs=args.inputs, selection_record=args.selection_record,
                            accounting=args.accounting)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"error: {error}\n")
    print(dumps({"arm": record["arm"], "seed": record["seed"], "model": record["model"],
                 "headline": {split: entry["headline"] for split, entry in record["evaluations"].items()}}))


if __name__ == "__main__":
    main()
