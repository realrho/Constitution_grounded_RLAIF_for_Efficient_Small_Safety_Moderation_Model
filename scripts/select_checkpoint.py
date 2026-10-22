"""Select one checkpoint per arm/seed from validation scores using the frozen protocol rule.

Rule (configs/protocol.json:checkpoint_selection): highest decision_binary_macro_f1 on the
shared validation Gold; values within 1e-12 tie and break by lower invalid_rate, then the
earlier step. Candidates are exactly the evaluation grid (every interval plus the final update).
Writes results/selection/<arm>/seed-<seed>/selection_record.json and never overwrites it.
"""
import argparse
from pathlib import Path

from policy_rlaif.campaign import dumps, select_checkpoint

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Parse --score STEP=PATH pairs and write the selection record."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--run", type=Path, required=True, help="train-external output directory")
    parser.add_argument("--score", action="append", required=True, metavar="STEP=PATH",
                        help="Validation score_predictions result for checkpoint-STEP (repeat)")
    parser.add_argument("--out", type=Path, help="Defaults to the protocol selection_record_path")
    args = parser.parse_args()
    try:
        scores = {}
        for item in args.score:
            step, _, path = item.partition("=")
            if not step.isdigit() or not path or int(step) in scores:
                raise ValueError(f"malformed or duplicate --score {item}")
            scores[int(step)] = Path(path)
        record = select_checkpoint(ROOT, args.arm, args.seed, args.run, scores, args.out)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(2, f"error: {error}\n")
    print(dumps({key: record[key] for key in ("arm", "seed", "selected_step", "selected_checkpoint", "selected_metrics")}))


if __name__ == "__main__":
    main()
