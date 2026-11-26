"""Aggregate one arm's measured seed runs using a frozen protocol.

Preferred: --registry --arm ARM reads the validated results/runs records (record_run.py).
Legacy: --runs points at a manifest listing per-seed metrics paths.
"""
import argparse
import hashlib
import json
from pathlib import Path

from policy_rlaif.evaluation.statistics import summarize_seeds
from policy_rlaif.io import read_json, read_jsonl, write_json
from policy_rlaif.evaluation.costs import aggregate_costs


def registry_summary(args) -> dict:
    """Summarize validated registry records of one trained arm across all frozen seeds."""
    from policy_rlaif.results_registry import registry_runs
    if not args.arm:
        raise ValueError("--registry requires --arm")
    if args.out.exists():
        raise ValueError("summary already exists; choose a new run path")
    root = args.protocol.resolve().parents[1]
    protocol = json.loads(args.protocol.read_bytes())
    if protocol.get("status") != "frozen":
        raise ValueError("finish and freeze the protocol before aggregating research results")
    protocol_hash = hashlib.sha256(args.protocol.read_bytes()).hexdigest()
    runs = registry_runs(root, args.arm, args.split, args.model)
    # campaign_scope may run a trained arm on a subset of training_seeds; require exactly that subset.
    from policy_rlaif.campaign import arm_seeds
    if None not in {run["seed"] for run in runs} and set(run["seed"] for run in runs) != set(arm_seeds(protocol, args.arm)):
        raise ValueError("registered seeds do not match the frozen protocol")
    report = summarize_seeds([{"seed": run["seed"] if run["seed"] is not None else 0, "result": run["result"]}
                              for run in runs], arm=args.arm, protocol_hash=protocol_hash)
    report["records"] = [str(run["record_path"].relative_to(root)) for run in runs]
    report["costs_by_seed"] = {str(run["seed"]): run["record"].get("costs") for run in runs}
    return report


def main() -> None:
    """Write a new summary from declared metrics files; reject unfinished protocols."""
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--runs", type=Path, help="Legacy per-arm manifest")
    source.add_argument("--registry", action="store_true", help="Use results/index.jsonl records")
    parser.add_argument("--arm", help="Arm to aggregate with --registry")
    parser.add_argument("--split", default="test", choices=["validation", "test"])
    parser.add_argument("--model", help="Model to aggregate with --registry when an arm has several")
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.registry:
            report = registry_summary(args)
            write_json(args.out, report)
            print(json.dumps({"arm": report["arm"], "seeds": report["seeds"]}, indent=2))
            return
        if args.out.exists():
            raise ValueError("summary already exists; choose a new run path")
        protocol_bytes = args.protocol.read_bytes()
        protocol = json.loads(protocol_bytes)
        if protocol.get("status") != "frozen" or '"TBU"' in json.dumps(protocol):
            raise ValueError("finish and freeze the protocol before aggregating research results")
        manifest = read_json(args.runs)
        protocol_hash = hashlib.sha256(protocol_bytes).hexdigest()
        if manifest["protocol_hash"] != protocol_hash:
            raise ValueError("run manifest protocol hash mismatch")
        runs = [{"seed": row["seed"], "result": read_json(args.runs.parent / row["metrics_path"])}
                for row in manifest["runs"]]
        if set(row["seed"] for row in runs) != set(protocol["training_seeds"]):
            raise ValueError("run seeds do not match the frozen protocol")
        report = summarize_seeds(runs, arm=manifest["arm"], protocol_hash=protocol_hash)
        costs = {}
        for row in manifest["runs"]:
            if "costs" in row:
                spec = row["costs"]
                datasets = [read_jsonl(args.runs.parent / spec[key]) if spec.get(key) else []
                            for key in ("training_path", "teacher_calls_path", "predictions_path")]
                costs[str(row["seed"])] = aggregate_costs(*datasets, accounting=spec.get("accounting"))
        report["costs_by_seed"] = costs
        write_json(args.out, report)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps({"arm": report["arm"], "seeds": report["seeds"]}, indent=2))


if __name__ == "__main__":
    main()
