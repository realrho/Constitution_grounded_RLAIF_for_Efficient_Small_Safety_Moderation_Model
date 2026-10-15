"""Validate the source policy bundle and optional training approval."""
import argparse
import json
from pathlib import Path
from policy_rlaif.constitution.validation import BUNDLE, validate_bundle

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-approved", action="store_true")
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    args = parser.parse_args()
    print(json.dumps(validate_bundle(args.bundle, require_approved=args.require_approved), ensure_ascii=False, indent=2))
