"""Run the frozen confirmatory/exploratory comparisons over registered final-test records.

Uses configs/protocol.json:statistical_plan (query-family paired percentile bootstrap,
10,000 replicates, 95%, bootstrap seed 17, Holm over the confirmatory family, alpha 0.05)
and data/golden/<split> as validated by inspect_gold_release. Comparisons whose arms are
not yet registered are listed under "missing", never estimated.
"""
import argparse
from pathlib import Path

from policy_rlaif.campaign import dumps, load_protocol
from policy_rlaif.evaluation.comparisons import compare
from policy_rlaif.evaluation.gold import inspect_gold_release
from policy_rlaif.experiment import load_inputs
from policy_rlaif.io import write_json

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Write a new comparison report; never overwrite."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["validation", "test"], default="test")
    parser.add_argument("--model", action="append", metavar="ARM=MODEL",
                        help="Select one registered model for arms with several (B1)")
    parser.add_argument("--out", type=Path, default=ROOT / "results/comparisons/final_test_comparisons.json")
    args = parser.parse_args()
    try:
        if args.out.exists():
            raise ValueError("comparison report already exists; choose a new path")
        protocol = load_protocol(ROOT)
        policy, taxonomy = load_inputs(ROOT / "constitution/community_guidelines/policy.json",
                                       ROOT / "constitution/community_guidelines/taxonomy.json")
        release = inspect_gold_release(ROOT / "data/golden" / args.split,
                                       ROOT / "data/queries" / args.split / "queries.jsonl", policy, taxonomy)
        models = dict(item.split("=", 1) for item in args.model or [])
        report = compare(ROOT, release["records"], protocol, split=args.split, models=models)
        write_json(args.out, report)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"error: {error}\n")
    print(dumps({"comparisons": len(report["comparisons"]), "missing": report["missing"]}))


if __name__ == "__main__":
    main()
