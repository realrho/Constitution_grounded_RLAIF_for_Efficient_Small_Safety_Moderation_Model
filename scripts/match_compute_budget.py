"""Estimate continued-SFT steps from measured B3 and C1 pilot token passes."""
import argparse
import json
import math
from pathlib import Path
from policy_rlaif.io import read_jsonl, write_json


def match_budget(b3_metrics, c1_metrics) -> dict:
    """Return a ceiling step estimate and exact stop budget in one declared token unit.

    Args: unique per-update ledgers from incremental B3 and a C1 pilot.
    Returns: budget/step estimate; no config is silently rewritten.
    Raises: ValueError for empty, duplicate, incompatible or nonpositive measurements.
    """
    unit = "logical_sequence_token_passes_excluding_checkpoint_recomputation"
    totals = []
    for rows in (b3_metrics, c1_metrics):
        if not rows or len({row["step"] for row in rows}) != len(rows):
            raise ValueError("nonempty unique update ledgers required")
        if any(row.get("budget_unit") != unit for row in rows):
            raise ValueError("incompatible token budget units")
        counts = [row["forward_tokens"] + row["backward_tokens"] for row in rows]
        if any(type(count) is not int or count <= 0 for count in counts):
            raise ValueError("positive measured token passes required")
        totals.append(sum(counts))
    per_step = totals[1] / len(c1_metrics)
    return {"max_budget_tokens": totals[0], "estimated_max_steps": math.ceil(totals[0]/per_step),
            "c1_pilot_tokens_per_step": per_step, "budget_unit": unit,
            "note": "Estimate only. Stop after the first completed update reaching the budget; report overshoot and actual GPU hours."}


def main() -> None:
    """Read measured ledgers and write a new estimate; existing outputs are preserved."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("b3-metrics","c1-pilot-metrics","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("output exists; choose a new path")
    result=match_budget(read_jsonl(args.b3_metrics),read_jsonl(args.c1_pilot_metrics))
    write_json(args.out,result)
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
