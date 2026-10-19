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


def paired_family_bootstrap(gold, prediction_a, prediction_b, family_ids, *,
                            iterations=10000, seed=17, confidence=0.95, metric=None) -> dict:
    """Resample entire families, preserving paired predictions and all family members.

    Args: aligned gold, predictions and family IDs; metric recomputes a dataset-level
        statistic (default binary macro-F1). Iterations/seed control Monte Carlo error.
    Returns: B minus A estimate, percentile interval and centered two-sided bootstrap p.
    Raises: ValueError for unaligned inputs, fewer than two families or undefined metrics.
        This conditional query-family interval does not capture training-seed uncertainty.
    """
    import numpy as np
    from . import binary_decision_f1
    metric = metric or binary_decision_f1
    n = len(gold)
    if not n or any(len(values) != n for values in (prediction_a, prediction_b, family_ids)):
        raise ValueError("paired inputs must be nonempty and aligned")
    if type(iterations) is not int or iterations < 100 or not 0 < confidence < 1:
        raise ValueError("at least 100 iterations and confidence in (0,1) are required")
    families = {}
    for index, family in enumerate(family_ids):
        if not isinstance(family, str) or not family.strip():
            raise ValueError("family IDs must be nonempty strings")
        families.setdefault(family, []).append(index)
    groups = list(families.values())
    if len(groups) < 2:
        raise ValueError("at least two independent families are required")

    def contrast(indices):
        """Recompute nonlinear metrics after resampling, never average per-item F1."""
        target = [gold[i] for i in indices]
        a = metric(target, [prediction_a[i] for i in indices])
        b = metric(target, [prediction_b[i] for i in indices])
        if a is None or b is None or not math.isfinite(a) or not math.isfinite(b):
            raise ValueError("undefined/nonfinite metric in paired bootstrap")
        return b - a

    estimate = contrast(range(n))
    randomizer = np.random.default_rng(seed)
    draws = np.empty(iterations)
    for iteration in range(iterations):
        indices = [i for group in randomizer.integers(len(groups), size=len(groups)) for i in groups[group]]
        draws[iteration] = contrast(indices)
    alpha = (1-confidence)/2
    lower, upper = np.quantile(draws, [alpha, 1-alpha])
    p = (1 + int(np.sum(np.abs(draws-estimate) >= abs(estimate)))) / (iterations+1)
    return {"difference_b_minus_a": estimate, "lower": float(lower), "upper": float(upper),
            "confidence": confidence, "iterations": iterations, "seed": seed,
            "families": len(groups), "queries": n, "p_value": p,
            "method": "family_paired_percentile_bootstrap_centered_null",
            "training_seed_uncertainty_included": False}


def holm_adjust(p_values: dict[str, float]) -> dict[str, float]:
    """Return monotone Holm family-wise adjusted p-values for prespecified comparisons.

    Args: named, finite raw p-values in [0,1].
    Returns: Adjusted values in the original mapping order; empty input returns {}.
    Raises: ValueError for malformed probabilities. No comparison family is inferred.
    """
    if any(type(p) not in (float, int) or not math.isfinite(p) or not 0 <= p <= 1 for p in p_values.values()):
        raise ValueError("p-values must be finite probabilities")
    ordered = sorted(p_values, key=lambda name: (p_values[name], name))
    adjusted, previous = {}, 0.0
    for rank, name in enumerate(ordered):
        previous = max(previous, min(1.0, (len(ordered)-rank)*p_values[name]))
        adjusted[name] = previous
    return {name: adjusted[name] for name in p_values}
