"""Validate the source policy bundle and optional training approval."""
import argparse
import json
from policy_rlaif.constitution.validation import BUNDLE, validate_bundle

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-approved", action="store_true")
    print(json.dumps(validate_bundle(require_approved=parser.parse_args().require_approved), ensure_ascii=False, indent=2))
