"""Re-hash results/index.jsonl, every run record and every copied metric/selection file."""
import argparse
from pathlib import Path

from policy_rlaif.campaign import dumps
from policy_rlaif.results_registry import validate_results

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    """Print record counts by arm; exit 2 on any changed or inconsistent record."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        report = validate_results(ROOT)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"error: {error}\n")
    print(dumps(report))


if __name__ == "__main__":
    main()
