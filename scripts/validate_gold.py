"""Check query/Gold alignment; pending or blocked releases cannot pass completeness checks."""
import argparse
import json
from pathlib import Path

from policy_rlaif.evaluation.gold import inspect_gold_release
from policy_rlaif.experiment import load_inputs


def main() -> None:
    """Print release counts; --require-complete rejects missing answers or source alignment."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["validation", "test"], required=True)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    policy, taxonomy = load_inputs(root / "constitution/community_guidelines/policy.json", root / "constitution/community_guidelines/taxonomy.json")
    try:
        report = inspect_gold_release(root / "data/golden" / args.split,
            root / "data/queries" / args.split / "queries.jsonl", policy, taxonomy, require_complete=args.require_complete)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "records"}, indent=2))


if __name__ == "__main__":
    main()
