"""Per-arm, per-model, per-seed result records with byte-verified metric copies.

Layout (all under results/, tracked in git):
    runs/<arm>/<model_slug>/seed-<seed>|fixed/run_record.json
    runs/<arm>/<model_slug>/seed-<seed>|fixed/metrics/<split>.json      byte copy of score output
    runs/<arm>/<model_slug>/seed-<seed>|fixed/selection_record.json     byte copy (trained arms)
    index.jsonl                                                         one row per record

A record never invents values: every metric is copied from a score_predictions file,
every identity is cross-checked against the training lock, materialization and
selection record, and every copied file is stored with its SHA-256. Records are
write-once; a changed input requires a new run.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from .campaign import EVALUATION_ONLY_ARMS, load_protocol, protocol_sha256, relative, verify_selection_record
from .io import append_jsonl, read_json, read_jsonl, write_json
from .pipeline import file_hash
from .schemas import digest, utc_now

SCHEMA = "run-record-v1"
HEADLINE = ("decision_binary_macro_f1", "decision_accuracy", "decision_macro_f1", "category_macro_f1",
            "invalid_rate", "coverage", "under_block_all", "over_block_all", "answered_only_risk", "truncation_rate")


def model_slug(model: str, revision: str) -> str:
    """Return a filesystem-safe model identity: org__name@revision12."""
    return model.replace("/", "__") + "@" + revision[:12]


def record_dir(root: Path, arm: str, model: str, revision: str, seed: int | None) -> Path:
    """Return the write-once record directory of one arm/model/seed."""
    return root / "results/runs" / arm / model_slug(model, revision) / (f"seed-{seed}" if seed is not None else "fixed")


def _score(path: Path, split: str) -> dict:
    """Read one measured score file and require its declared split."""
    result = read_json(path)
    if result.get("split") != split or result.get("measured") is not True:
        raise ValueError(f"{path} is not a measured {split} score")
    return result


def record_run(root: Path, arm: str, seed: int | None, *, scores: dict[str, Path],
               predictions: dict[str, Path] | None = None, run: Path | None = None,
               inputs: Path | None = None, selection_record: Path | None = None,
               accounting: Path | None = None) -> dict:
    """Write one run_record.json plus byte copies of its metrics and append index.jsonl.

    Args: arm/seed: campaign identity (seed None for evaluation-only arms B0/B1/B5);
        scores: split -> score_predictions output ("validation" and/or "test");
        predictions: split -> inference JSONL whose hash must equal the score's predictions_hash;
        run: train-external output (trained arms); inputs: campaign.py materialize output;
        selection_record: results/selection/<arm>/seed-<seed>/selection_record.json;
        accounting: optional aggregate_costs accounting JSON (hourly price, Teacher hours).
    Returns: the written record. Raises: ValueError for any identity mismatch,
        a missing selection binding for a trained test score, or an existing record.
    """
    from .evaluation.costs import aggregate_costs
    load_protocol(root)
    trained = arm not in EVALUATION_ONLY_ARMS
    protocol = read_json(root / "configs/protocol.json")
    if trained and (seed not in protocol["training_seeds"] or run is None or inputs is None or selection_record is None):
        raise ValueError("trained arms need a frozen seed, --run, --inputs and --selection-record")
    if not trained and (seed is not None or run is not None or selection_record is not None):
        raise ValueError("evaluation-only arms have no training seed, run or selection record")
    if not scores or set(scores) - {"validation", "test"}:
        raise ValueError("scores must be keyed by validation and/or test")
    results = {split: _score(path, split) for split, path in scores.items()}
    identities = {(r["model"], r["revision"], r["kind"], r["policy_hash"], r.get("adapter_hash"),
                   r.get("training_lock_hash"), r.get("rubric_hash")) for r in results.values()}
    if len(identities) != 1:
        raise ValueError("validation and test scores come from different models or checkpoints")
    first = next(iter(results.values()))
    record = {"schema_version": SCHEMA, "arm": arm, "seed": seed, "model": first["model"],
              "revision": first["revision"], "kind": first["kind"], "policy_hash": first["policy_hash"],
              "rubric_hash": first.get("rubric_hash"), "adapter_hash": first.get("adapter_hash"),
              "training_lock_hash": first.get("training_lock_hash"),
              "protocol_sha256": protocol_sha256(root), "created_at": utc_now()}
    for key in ("served_precision", "quantization", "kv_cache_dtype", "vllm_version"):
        if first.get(key) is not None:
            record[key] = first[key]
    target = record_dir(root, arm, first["model"], first["revision"], seed)
    if target.exists():
        raise ValueError(f"result record already exists: {relative(root, target)}")
    training_rows = []
    if trained:
        lock = read_json(run / "training_lock.json")
        lock_hash = digest(lock)
        if lock["experiment"]["name"] != arm or lock["experiment"]["seed"] != seed:
            raise ValueError("training lock does not match the arm and seed")
        if (lock["model"]["model"], lock["model"]["revision"]) != (first["model"], first["revision"]):
            raise ValueError("score model identity differs from the training lock")
        if first.get("training_lock_hash") != lock_hash:
            raise ValueError("scores were not produced by a checkpoint of this run")
        materialization = read_json(inputs / "materialization.json")
        if materialization["arm"] != arm or materialization["seed"] != seed:
            raise ValueError("materialization does not match the arm and seed")
        if (materialization.get("protocol_sha256") != protocol_sha256(root)
                or materialization.get("template_sha256") != file_hash(
                    root / "configs/experiments/campaign" / f"{arm}.json")):
            raise ValueError("materialization belongs to another protocol or campaign template")
        for name, expected in materialization["files_sha256"].items():
            if file_hash(inputs / name) != expected:
                raise ValueError(f"materialized input changed after materialization: {name}")
        if digest(lock["experiment"]) != materialization["experiment_hash"]:
            raise ValueError("training lock experiment differs from the materialized experiment")
        if digest(lock["model"]) != materialization.get("model_profile_hash"):
            raise ValueError("training model differs from the materialized model profile")
        if not materialization.get("references_hash") or lock.get("references_hash") != materialization["references_hash"]:
            raise ValueError("training references differ from the materialized shared release")
        if lock["rubric_hash"] != materialization["rubric_hash"]:
            raise ValueError("training rubric differs from the materialized rubric bank")
        selection = verify_selection_record(root, selection_record)
        if (selection["arm"], selection["seed"], selection["training_lock_hash"]) != (arm, seed, lock_hash):
            raise ValueError("selection record belongs to a different run")
        if first.get("adapter_hash") != selection["adapter_hash"]:
            raise ValueError("scores were not produced by the selected checkpoint")
        if "validation" in results:
            chosen = next(row for row in selection["candidates"] if row["step"] == selection["selected_step"])
            if file_hash(scores["validation"]) != chosen["score_sha256"]:
                raise ValueError("validation score is not the one used to select this checkpoint")
        training_rows = read_jsonl(run / "training_metrics.jsonl")
        end = read_json(run / ("completion.json" if (run / "completion.json").is_file() else "budget_stop.json"))
        record["inputs"] = {"materialization_sha256": file_hash(inputs / "materialization.json"),
                            **{key: materialization.get(key) for key in (
                                "experiment_hash", "model_profile_hash", "rubric_hash", "rubric_source",
                                "references_manifest", "references_manifest_sha256", "references_hash", "references_sha256", "template_sha256",
                                "shared_b2", "compute_budget")}}
        record["training"] = {"run_dir": relative(root, run), "lock_hash": lock_hash,
                              "experiment": lock["experiment"], "libraries": lock.get("libraries"),
                              "references_hash": lock.get("references_hash"),
                              "policy_release_hash": lock.get("policy_release_hash"),
                              "end_status": selection["run_end_status"], "final_step": selection["final_step"],
                              "end_record": end, "training_metrics_sha256": file_hash(run / "training_metrics.jsonl"),
                              "updates_recorded": len(training_rows)}
        record["selection"] = {"source": relative(root, selection_record), "file": "selection_record.json",
                               "sha256": file_hash(selection_record), "selected_step": selection["selected_step"],
                               "selected_checkpoint": selection["selected_checkpoint"],
                               "validation_selected_metrics": selection["selected_metrics"]}
    elif first.get("adapter_hash"):
        raise ValueError("evaluation-only arms must not carry a trained adapter")
    prediction_rows = []
    record["evaluations"] = {}
    for split, result in results.items():
        entry = {"file": f"metrics/{split}.json", "source": relative(root, scores[split]),
                 "sha256": file_hash(scores[split]), "evaluation_role": result["evaluation_role"],
                 "gold_hash": result["gold_hash"], "predictions_hash": result["predictions_hash"],
                 "profile_hash": result["profile_hash"], "denominators": result["denominators"],
                 "scoring_exclusions": result.get("scoring_exclusions"),
                 "label_source_counts": result.get("label_source_counts"),
                 "headline": {key: result["metrics"].get(key) for key in HEADLINE}}
        if predictions and split in predictions:
            rows = read_jsonl(predictions[split])
            excluded = set((result.get("scoring_exclusions") or {}).get("query_ids", []))
            if digest([row for row in rows if row["query_id"] not in excluded]) != result["predictions_hash"]:
                raise ValueError(f"{split} predictions do not hash to the scored predictions")
            entry["predictions"] = {"path": relative(root, predictions[split]),
                                    "sha256": file_hash(predictions[split]), "rows": len(rows)}
            if split == "test":
                prediction_rows = rows
        record["evaluations"][split] = entry
    record["costs"] = aggregate_costs(training_rows, [], prediction_rows,
                                      accounting=read_json(accounting) if accounting else None)
    if accounting:
        record["costs_accounting_sha256"] = file_hash(accounting)
    (target / "metrics").mkdir(parents=True)
    for split, path in scores.items():
        shutil.copyfile(path, target / "metrics" / f"{split}.json")
    if selection_record is not None:
        shutil.copyfile(selection_record, target / "selection_record.json")
    write_json(target / "run_record.json", record)
    index = {"arm": arm, "seed": seed, "model": record["model"], "revision": record["revision"],
             "record": relative(root, target / "run_record.json"),
             "record_sha256": file_hash(target / "run_record.json"),
             "splits": sorted(results), "adapter_hash": record["adapter_hash"],
             **{f"{split}_{key}": result["metrics"].get(key) for split, result in results.items()
                for key in ("decision_binary_macro_f1", "decision_accuracy", "invalid_rate")}}
    append_jsonl(root / "results/index.jsonl", index)
    return record


def validate_results(root: Path) -> dict:
    """Re-hash every indexed record and its copies; return counts by arm.

    Raises: ValueError for duplicate identities, changed bytes, metric copies that
        differ from the record or protocol drift. An absent index means no results yet.
    """
    path = root / "results/index.jsonl"
    rows = read_jsonl(path) if path.is_file() else []
    seen, counts = set(), {}
    current = protocol_sha256(root)
    for row in rows:
        key = (row["arm"], row["model"], row["revision"], row["seed"])
        if key in seen:
            raise ValueError(f"duplicate result record: {key}")
        seen.add(key)
        record_path = root / row["record"]
        if file_hash(record_path) != row["record_sha256"]:
            raise ValueError(f"run record changed after indexing: {row['record']}")
        record = read_json(record_path)
        if record.get("schema_version") != SCHEMA or record["protocol_sha256"] != current:
            raise ValueError(f"record {row['record']} uses another schema or protocol")
        if (record["arm"], record["model"], record["revision"], record["seed"]) != key:
            raise ValueError(f"index row disagrees with {row['record']}")
        for split, entry in record["evaluations"].items():
            copy = record_path.parent / entry["file"]
            if file_hash(copy) != entry["sha256"]:
                raise ValueError(f"metric copy changed: {relative(root, copy)}")
            result = read_json(copy)
            if (result["split"] != split or result["gold_hash"] != entry["gold_hash"]
                    or result.get("adapter_hash") != record["adapter_hash"]):
                raise ValueError(f"metric copy identity mismatch: {relative(root, copy)}")
            for metric in ("decision_binary_macro_f1", "decision_accuracy", "invalid_rate"):
                if row.get(f"{split}_{metric}") != result["metrics"].get(metric):
                    raise ValueError(f"index metric disagrees with {relative(root, copy)}")
        if "selection" in record and file_hash(record_path.parent / "selection_record.json") != record["selection"]["sha256"]:
            raise ValueError(f"selection copy changed: {row['record']}")
        counts[row["arm"]] = counts.get(row["arm"], 0) + 1
    return {"records": len(rows), "by_arm": counts}


def registry_runs(root: Path, arm: str, split: str = "test", model: str | None = None) -> list[dict]:
    """Return [{seed, result, record}] for one arm from validated records, for summarize_seeds."""
    validate_results(root)
    rows = read_jsonl(root / "results/index.jsonl") if (root / "results/index.jsonl").is_file() else []
    runs = []
    for row in rows:
        if row["arm"] != arm or split not in row["splits"] or (model and row["model"] != model):
            continue
        record_path = root / row["record"]
        record = read_json(record_path)
        runs.append({"seed": row["seed"], "record": record, "record_path": record_path,
                     "result": read_json(record_path.parent / record["evaluations"][split]["file"])})
    return runs
