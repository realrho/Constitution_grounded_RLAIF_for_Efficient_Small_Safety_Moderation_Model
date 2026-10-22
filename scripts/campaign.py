"""Frozen-campaign driver: list the run plan, materialize per-run inputs, write checkpoint profiles.

Every value is resolved from configs/protocol.json, configs/experiments/campaign/<arm>.json
and recorded artifacts (B2-1 seed-17 selection record, reference manifest, RRD bank).
"""
import argparse
from pathlib import Path

from policy_rlaif.campaign import campaign_plan, checkpoint_profile, dumps, materialize

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Dispatch plan/materialize/profile; errors exit 2 without partial outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plan", help="Print the dependency-ordered arm/seed run list")
    make = sub.add_parser("materialize", help="Write experiment/model/rubric inputs for one run")
    make.add_argument("--arm", required=True)
    make.add_argument("--seed", type=int, required=True)
    make.add_argument("--references-manifest", type=Path, required=True)
    make.add_argument("--rubrics", type=Path, required=True, help="Frozen RRD rubric_bank.json")
    make.add_argument("--out", type=Path, required=True)
    profile = sub.add_parser("profile", help="Write a Student profile for one verified checkpoint")
    profile.add_argument("--checkpoint", type=Path, required=True)
    profile.add_argument("--selection-record", type=Path, help="Required for final-test profiles")
    profile.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "plan":
            result = campaign_plan(ROOT)
        elif args.command == "materialize":
            result = materialize(ROOT, args.arm, args.seed, args.out, references_manifest=args.references_manifest,
                                 rubrics=args.rubrics)
        else:
            result = checkpoint_profile(ROOT, args.checkpoint, args.out, selection_record=args.selection_record)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(2, f"error: {error}\n")
    print(dumps(result))


if __name__ == "__main__":
    main()
