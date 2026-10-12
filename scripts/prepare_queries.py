"""Freeze research search queries after checking provenance and split leakage."""
import argparse
import json
from pathlib import Path

from policy_rlaif.datasets import freeze_queries


def main() -> None:
    """Create one snapshot from repository-relative inputs; exit 2 on invalid data."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("data/manifest.json"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = freeze_queries(Path(__file__).resolve().parents[1], args.manifest, args.out)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps({"status": report["status"], "counts": {
        row["split"]: row["record_count"] for row in report["splits"]}}, indent=2))


if __name__ == "__main__":
    main()
