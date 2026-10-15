"""Regenerate or verify the constitution's CSV and GitHub reading tables."""
import argparse
import json
from pathlib import Path

from policy_rlaif.constitution.tables import export_tables
from policy_rlaif.constitution.validation import BUNDLE


def main() -> None:
    """Write tables by default; --check exits 2 when a derived file is stale."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    args = parser.parse_args()
    try:
        print(json.dumps(export_tables(args.bundle, check=args.check), indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
