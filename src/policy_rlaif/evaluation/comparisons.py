"""Prespecified paired arm comparisons over registered result records.

Each comparison "X_vs_Y" reports X minus Y on the frozen metric with the
query-family paired percentile bootstrap, separately for every training seed. An
evaluation-only arm (B0, B1, B5) has one fixed record that pairs with every seed.
Holm adjustment covers every confirmatory comparison at every seed as one family.
Exploratory comparisons are reported unadjusted.
"""
from __future__ import annotations

import math
from pathlib import Path

from . import binary_decision_f1
from .statistics import holm_adjust, paired_family_bootstrap
from ..io import read_jsonl
from ..pipeline import file_hash
from ..schemas import digest

HOLM_FAMILY = "every confirmatory comparison at every training seed"


def decisions(rows: list[dict], excluded: set[str]) -> dict[str, str]:
    """Map query_id to the scored decision; invalid, truncated or unmappable rows stay errors."""
    out = {}
    for row in rows:
        if row["query_id"] in excluded:
            continue
        parsed = row.get("parsed")
        valid = parsed and not row.get("truncated") and not row.get("error")
        fallback = "invalid" if row["kind"] in {"student", "teacher"} else "unmappable"
        out[row["query_id"]] = (parsed.get("decision") or fallback) if valid else fallback
    return out


def _arm_records(root: Path, arm: str, split: str, model: str | None) -> list[dict]:
    """Return registered records of one arm that carry predictions for split."""
    from ..results_registry import registry_runs
    runs = [run for run in registry_runs(root, arm, split, model)
            if "predictions" in run["record"]["evaluations"][split]]
    models = {(run["record"]["model"], run["record"]["revision"]) for run in runs}
    if len(models) > 1:
        raise ValueError(f"{arm} has several registered models; pass --model {arm}=<model>")
    return runs


def _aligned(root: Path, run: dict, split: str, gold_ids: list[str]) -> list[str]:
    """Read the registered prediction file, verify it and align it with Gold order."""
    entry = run["record"]["evaluations"][split]
    path = root / entry["predictions"]["path"]
    if file_hash(path) != entry["predictions"]["sha256"]:
        raise ValueError(f"registered predictions changed: {entry['predictions']['path']}")
    excluded = set((entry.get("scoring_exclusions") or {}).get("query_ids", []))
    mapped = decisions(read_jsonl(path), excluded)
    if set(mapped) != set(gold_ids):
        raise ValueError("registered predictions do not cover the scored Gold queries")
    return [mapped[query_id] for query_id in gold_ids]


def compare(root: Path, gold_records: list, protocol: dict, *, split: str = "test",
            models: dict[str, str] | None = None, iterations: int | None = None) -> dict:
    """Run every frozen comparison whose two arms are registered; list the missing ones.

    Args: gold_records: validated GoldRecord list of split (inspect_gold_release);
        protocol: frozen protocol; models: arm -> model for arms with several models;
        iterations: override only for tests (the protocol value is used otherwise).
    Returns: report with per-seed intervals, raw and Holm-adjusted p-values.
    Raises: ValueError when Gold differs from the scored Gold, or recomputed F1
        differs from the registered metric.
    """
    plan = protocol["statistical_plan"]["paired_interval_method_and_replicates"]
    if plan["metric"] != "decision_binary_macro_f1":
        raise ValueError("comparison tooling implements decision_binary_macro_f1 only")
    alpha = protocol["statistical_plan"]["alpha"]
    gold_hash = digest([record.model_dump() for record in gold_records])
    gold_ids = [record.query.query_id for record in gold_records]
    truth = [record.output.decision for record in gold_records]
    families = [record.query.family_id for record in gold_records]
    models = models or {}
    cache: dict[str, list[dict]] = {}

    def runs(arm: str) -> list[dict]:
        """Load each arm once and verify its Gold binding and recomputed metric."""
        if arm not in cache:
            loaded = _arm_records(root, arm, split, models.get(arm))
            for run in loaded:
                if run["result"]["gold_hash"] != gold_hash:
                    raise ValueError(f"{arm} was scored against a different {split} Gold")
                run["decisions"] = _aligned(root, run, split, gold_ids)
                recomputed = binary_decision_f1(truth, run["decisions"])
                registered = run["result"]["metrics"]["decision_binary_macro_f1"]
                if registered is None or not math.isclose(recomputed, registered, abs_tol=1e-12):
                    raise ValueError(f"{arm} recomputed binary F1 differs from its registered metric")
            cache[arm] = loaded
        return cache[arm]

    report = {"schema_version": "comparisons-v1", "split": split, "gold_hash": gold_hash,
              "metric": plan["metric"], "method": plan["method"], "replicates": iterations or plan["replicates"],
              "confidence": plan["confidence"], "bootstrap_seed": plan["bootstrap_seed"],
              "holm_family": HOLM_FAMILY, "alpha": alpha, "comparisons": [], "missing": []}
    for role in ("confirmatory", "exploratory"):
        for name in protocol["comparisons"][role]:
            arms = name.removesuffix("_cost_efficiency").split("_vs_")
            treatment, control = arms[0], arms[1]
            left, right = runs(treatment), runs(control)
            if not left or not right:
                report["missing"].append({"comparison": name, "role": role,
                                          "absent_arms": [arm for arm, rows in ((treatment, left), (control, right)) if not rows]})
                continue
            by_seed = lambda rows: {row["seed"]: row for row in rows}
            a, b = by_seed(right), by_seed(left)
            if None in a and None in b:
                seeds = [None]
            elif None in a or None in b:
                seeds = sorted(set(b) if None in a else set(a))
            else:
                seeds = sorted(set(a) & set(b))
            for missing_seed in set(protocol["training_seeds"]) - set(seeds):
                report["missing"].append({"comparison": name, "role": role, "seed": missing_seed,
                                          "reason": "paired training-seed records are incomplete"})
            for seed in seeds:
                control_run = a.get(seed, a.get(None))
                treatment_run = b.get(seed, b.get(None))
                result = paired_family_bootstrap(truth, control_run["decisions"], treatment_run["decisions"], families,
                                                 iterations=iterations or plan["replicates"],
                                                 seed=plan["bootstrap_seed"], confidence=plan["confidence"])
                row = {"comparison": name, "role": role, "treatment": treatment, "control": control,
                       "seed": seed, "treatment_record": str(treatment_run["record_path"].relative_to(root)),
                       "control_record": str(control_run["record_path"].relative_to(root)),
                       "treatment_f1": binary_decision_f1(truth, treatment_run["decisions"]),
                       "control_f1": binary_decision_f1(truth, control_run["decisions"]),
                       **{("bootstrap_seed" if key == "seed" else key): value for key, value in result.items()}}
                if name.endswith("_cost_efficiency"):
                    costs = lambda run: run["record"].get("costs", {})
                    row["costs"] = {arm: {key: costs(run).get(key) for key in (
                        "training_gpu_hours", "forward_tokens", "backward_tokens",
                        "generated_tokens_including_discarded")}
                        for arm, run in ((treatment, treatment_run), (control, control_run))}
                report["comparisons"].append(row)
    keys = {f"{row['comparison']}@seed-{row['seed']}": row for row in report["comparisons"] if row["role"] == "confirmatory"}
    # Missing runs must not shrink the prespecified multiplicity family. Treat their
    # unobserved tests as p=1 for adjustment only; never report them as measured tests.
    planned = {f"{name}@seed-{seed}": 1.0 for name in protocol["comparisons"]["confirmatory"]
               for seed in protocol["training_seeds"]}
    if not keys.keys() <= planned.keys():
        raise ValueError("confirmatory result falls outside the frozen comparison/seed family")
    adjusted = holm_adjust({**planned, **{key: row["p_value"] for key, row in keys.items()}})
    for key, row in keys.items():
        row["holm_p_value"] = adjusted[key]
        row["reject_null_at_alpha"] = adjusted[key] <= alpha
    report["holm_family_size"] = len(planned)
    report["holm_observed_tests"] = len(keys)
    report["confirmatory_complete"] = keys.keys() == planned.keys()
    return report
