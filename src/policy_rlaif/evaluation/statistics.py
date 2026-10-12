"""Aggregate comparable measured runs without hiding missing metrics or seed count."""
from __future__ import annotations

import math
import re
from statistics import mean, stdev


def summarize_seeds(runs: list[dict], *, arm: str, protocol_hash: str) -> dict:
    """Return mean/sample SD for metrics from distinct training seeds.

    Args:
        runs: Records with integer seed and a score_predictions result as result.
        arm: One experimental arm; different arms must be summarized separately.
        protocol_hash: SHA-256 of the protocol shared by these runs.
    Returns:
        Summary with identities, included seeds and per-metric availability counts.
        A missing metric in any run makes its aggregate null; one seed has no SD.
    Raises:
        ValueError: Mixed identities, duplicate seeds, fixtures or nonfinite metrics.
    """
    if not runs or not arm.strip() or not re.fullmatch(r"[0-9a-f]{64}", protocol_hash):
        raise ValueError("nonempty runs, arm and a frozen protocol hash are required")
    seeds = [run["seed"] for run in runs]
    if any(type(seed) is not int for seed in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("each run must have a distinct integer training seed")
    fields = ("model", "revision", "kind", "policy_hash", "gold_hash", "split", "rubric_hash")
    results = [run["result"] for run in runs]
    identity = {field: results[0].get(field) for field in fields}
    if any(not identity[key] for key in fields if key != "rubric_hash"):
        raise ValueError("incomplete evaluation identity")
    names = set(results[0]["metrics"])
    for result in results:
        if result.get("measured") is not True:
            raise ValueError("seed aggregation requires measured results, not fixtures")
        if any(result.get(key) != identity[key] for key in fields):
            raise ValueError("mixed model, constitution, rubric, gold or split identities")
        if (set(result["metrics"]) != names or result["denominators"]["all"] <= 0
                or result["denominators"]["all"] != results[0]["denominators"]["all"]):
            raise ValueError("inconsistent metrics or empty evaluation")
    summary = {}
    for name in sorted(names):
        values = [result["metrics"][name] for result in results]
        present = [value for value in values if value is not None]
        if any(type(value) not in {int, float} or not math.isfinite(value) for value in present):
            raise ValueError(f"nonfinite or nonnumeric metric: {name}")
        complete = len(present) == len(runs)
        summary[name] = {"mean": mean(present) if complete else None,
                         "sample_sd": stdev(present) if complete and len(present) > 1 else None,
                         "available_seeds": len(present), "total_seeds": len(runs)}
    return {"schema_version": "1.0", "arm": arm, "protocol_hash": protocol_hash,
            **identity, "seeds": seeds, "metrics": summary,
            "prediction_hashes": [result["predictions_hash"] for result in results],
            "profile_hashes": [result["profile_hash"] for result in results],
            "note": "Descriptive seed variability only; no confidence interval or significance claim."}
