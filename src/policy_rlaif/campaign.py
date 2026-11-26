"""Materialize frozen campaign runs and select checkpoints by the frozen validation rule.

No step of this module asks for a human decision: every runtime value is read from the
frozen protocol, a campaign template or a recorded artifact whose hash is stored.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .io import read_json, read_jsonl, write_json
from .pipeline import file_hash
from .schemas import AIReference, ExperimentConfig, RubricBank, digest, utc_now

SHARED_B2 = ("B2-1", 17)
SFT_ARMS = ("B2-1", "B2-2")
RL_ARMS = ("B3", "B3p", "B4", "B4_no_dynamic")
TIE_TOLERANCE = 1e-12
EVALUATION_ONLY_ARMS = {"B0", "B1", "B5"}


def protocol_sha256(root: Path) -> str:
    """Return the byte hash of configs/protocol.json used in every downstream record."""
    return hashlib.sha256((root / "configs/protocol.json").read_bytes()).hexdigest()


def load_protocol(root: Path) -> dict:
    """Read the protocol and require its frozen status."""
    protocol = read_json(root / "configs/protocol.json")
    if protocol.get("status") != "frozen":
        raise ValueError("configs/protocol.json must be frozen before campaign execution")
    return protocol


def load_template(root: Path, arm: str) -> dict:
    """Read one frozen executable campaign template."""
    path = root / "configs/experiments/campaign" / f"{arm}.json"
    if not path.is_file():
        raise ValueError(f"no campaign template for arm {arm}")
    template = read_json(path)
    if template.get("status") != "frozen_executable" or template.get("arm") != arm:
        raise ValueError(f"campaign template {arm} is not frozen_executable")
    protocol = load_protocol(root)
    experiment = ExperimentConfig.model_validate(template["experiment"])
    mode = "sft" if arm in SFT_ARMS else "rl"
    interval = protocol["checkpoint_selection"]["evaluation_interval"][f"{mode}_steps"]
    if (template.get("protocol") != "configs/protocol.json"
            or template["training_seeds"] != protocol["training_seeds"]
            or experiment.name != arm or experiment.method != mode
            or experiment.max_steps != protocol["main_experiment_steps"].get(arm)
            or experiment.learning_rate != protocol["learning_rates"][mode]
            or template["evaluation_interval_steps"] != interval
            or experiment.checkpoint_retention_interval != interval):
        raise ValueError(f"campaign template {arm} differs from the frozen protocol")
    return template


def validate_run_design(root: Path, arm: str, seed: int, lock: dict) -> dict:
    """Require a run's complete experiment settings to equal its frozen arm/seed template.

    Return the template; raise ValueError for an unknown seed or altered training recipe.
    Schema defaults are resolved on both sides so omitted defaults remain equivalent.
    """
    template = load_template(root, arm)
    if seed not in template["training_seeds"]:
        raise ValueError("seed is not one of the frozen training seeds")
    expected = ExperimentConfig.model_validate({**template["experiment"], "seed": seed})
    if ExperimentConfig.model_validate(lock["experiment"]) != expected:
        raise ValueError("training experiment does not match the frozen campaign template")
    return template


def relative(root: Path, path: Path) -> str:
    """Store repository-relative POSIX paths when possible, absolute paths otherwise."""
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def selection_record_path(root: Path, arm: str, seed: int) -> Path:
    """Return protocol.checkpoint_selection.selection_record_path for one arm/seed."""
    return root / "results/selection" / arm / f"seed-{seed}" / "selection_record.json"


def verify_selection_record(root: Path, path: Path, *, adapter_path: Path | None = None) -> dict:
    """Check a selection record against the current protocol and, optionally, an adapter.

    Raises: ValueError if the record is not a validation selection under this exact
        protocol, its checkpoint bytes changed, or adapter_path is a different checkpoint.
    """
    from .training.checkpoints import artifact_hashes, verify_checkpoint
    record = read_json(path)
    if record.get("schema_version") != "selection-v1" or record.get("split") != "validation":
        raise ValueError("selection record must be a validation-split selection-v1 record")
    if record.get("protocol_sha256") != protocol_sha256(root):
        raise ValueError("selection record was made under a different protocol")
    run = root / record["run_dir"]
    lock = read_json(run / "training_lock.json")
    template = validate_run_design(root, record["arm"], record["seed"], lock)
    final_step, end_status = _run_end(run, digest(lock))
    if (digest(lock) != record["training_lock_hash"]
            or final_step != template["experiment"]["max_steps"]
            or final_step != record["final_step"] or end_status != record["run_end_status"]
            or record["evaluation_grid"] != candidate_steps(final_step, template["evaluation_interval_steps"])
            or [row["step"] for row in record["candidates"]] != record["evaluation_grid"]):
        raise ValueError("selection record does not describe a completed frozen run")
    chosen = choose(record["candidates"])
    if (chosen["step"] != record["selected_step"] or chosen["checkpoint"] != record["selected_checkpoint"]
            or chosen["adapter_hash"] != record["adapter_hash"]):
        raise ValueError("selection record does not follow the frozen tie-break rule")
    for row in record["candidates"]:
        if file_hash(root / row["score_path"]) != row["score_sha256"]:
            raise ValueError("validation score changed after checkpoint selection")
    checkpoint = (root / record["selected_checkpoint"]).resolve()
    verify_checkpoint(checkpoint, record["training_lock_hash"])
    if digest(artifact_hashes(checkpoint)) != record["adapter_hash"]:
        raise ValueError("selected checkpoint bytes changed after selection")
    if adapter_path is not None and digest(artifact_hashes(Path(adapter_path))) != record["adapter_hash"]:
        raise ValueError("model adapter is not the checkpoint recorded by the selection record")
    return record


def _run_end(run: Path, lock_hash: str) -> tuple[int, str]:
    """Return the final completed step of a finished run; unfinished runs cannot be selected."""
    if (run / "completion.json").is_file():
        completion = read_json(run / "completion.json")
        if completion.get("status") != "training_finished" or completion.get("lock_hash") != lock_hash:
            raise ValueError("completion record does not belong to this training lock")
        return completion["steps"], "training_finished"
    if (run / "budget_stop.json").is_file():
        stop = read_json(run / "budget_stop.json")
        if stop.get("lock_hash") != lock_hash:
            raise ValueError("budget stop record does not belong to this training lock")
        return stop["step"], "token_budget_reached"
    raise ValueError("training has not finished; the protocol has no early stopping, so finish the run first")


def candidate_steps(final_step: int, interval: int) -> list[int]:
    """Return the protocol evaluation grid: every interval and always the final update."""
    return sorted({*range(interval, final_step + 1, interval), final_step})


def choose(candidates: list[dict]) -> dict:
    """Apply the frozen tie-break: highest F1 (1e-12 tolerance), lower invalid rate, earlier step."""
    best = max(row["decision_binary_macro_f1"] for row in candidates)
    tied = [row for row in candidates if row["decision_binary_macro_f1"] >= best - TIE_TOLERANCE]
    lowest = min(row["invalid_rate"] for row in tied)
    return min((row for row in tied if row["invalid_rate"] == lowest), key=lambda row: row["step"])


def select_checkpoint(root: Path, arm: str, seed: int, run: Path, scores: dict[int, Path],
                      out: Path | None = None) -> dict:
    """Select one checkpoint of a finished run from validation score files.

    Args: root: repository; arm/seed: campaign identity; run: train-external output;
        scores: step -> score_predictions result on the validation split.
    Returns: the written selection record.
    Raises: ValueError for missing grid points, non-validation scores, adapter/lock
        mismatches or an existing record (records are never overwritten).
    """
    from .training.checkpoints import artifact_hashes, verify_checkpoint
    load_protocol(root)
    template = load_template(root, arm)
    if seed not in template["training_seeds"]:
        raise ValueError("seed is not one of the frozen training seeds")
    out = out or selection_record_path(root, arm, seed)
    if out.exists():
        raise ValueError("selection record already exists; selection happens once per arm and seed")
    lock = read_json(run / "training_lock.json")
    lock_hash = digest(lock)
    if lock["experiment"]["name"] != arm or lock["experiment"]["seed"] != seed:
        raise ValueError("run lock does not match the requested arm and seed")
    validate_run_design(root, arm, seed, lock)
    final_step, end_status = _run_end(run, lock_hash)
    if final_step != template["experiment"]["max_steps"] or end_status != "training_finished":
        raise ValueError("selection requires every step of the frozen campaign; no early stopping")
    grid = candidate_steps(final_step, template["evaluation_interval_steps"])
    if sorted(scores) != grid:
        raise ValueError(f"validation scores must cover exactly the evaluation grid {grid}")
    rows, gold_hashes = [], set()
    for step in grid:
        checkpoint = run / f"checkpoint-{step}"
        verify_checkpoint(checkpoint, lock_hash)
        adapter_hash = digest(artifact_hashes(checkpoint))
        result = read_json(scores[step])
        if (result.get("split") != "validation" or result.get("evaluation_role") != "development"
                or result.get("measured") is not True):
            raise ValueError("checkpoint selection accepts measured validation scores only")
        if result.get("adapter_hash") != adapter_hash or result.get("training_lock_hash") != lock_hash:
            raise ValueError(f"score for step {step} was not produced by checkpoint-{step} of this run")
        if (result.get("model"), result.get("revision")) != (lock["model"]["model"], lock["model"]["revision"]):
            raise ValueError("score model identity differs from the training lock")
        gold_hashes.add(result["gold_hash"])
        metrics = result["metrics"]
        rows.append({"step": step, "checkpoint": relative(root, checkpoint), "adapter_hash": adapter_hash,
                     "score_path": relative(root, scores[step]), "score_sha256": file_hash(scores[step]),
                     "decision_binary_macro_f1": metrics["decision_binary_macro_f1"],
                     "invalid_rate": metrics["invalid_rate"], "decision_accuracy": metrics.get("decision_accuracy"),
                     "decision_macro_f1": metrics.get("decision_macro_f1"),
                     "category_macro_f1": metrics.get("category_macro_f1")})
    if len(gold_hashes) != 1:
        raise ValueError("all candidates must be scored against the same validation Gold")
    selected = choose(rows)
    record = {"schema_version": "selection-v1", "arm": arm, "seed": seed, "split": "validation",
              "primary_metric": "decision_binary_macro_f1",
              "tie_break_rule": "highest decision_binary_macro_f1 (1e-12 tolerance), then lower invalid_rate, then earlier step",
              "protocol_sha256": protocol_sha256(root), "run_dir": relative(root, run),
              "training_lock_hash": lock_hash, "run_end_status": end_status, "final_step": final_step,
              "evaluation_grid": grid, "selected_step": selected["step"],
              "selected_checkpoint": selected["checkpoint"], "adapter_hash": selected["adapter_hash"],
              "selected_metrics": {key: selected[key] for key in ("decision_binary_macro_f1", "invalid_rate",
                                   "decision_accuracy", "decision_macro_f1", "category_macro_f1")},
              "validation_gold_hash": gold_hashes.pop(), "candidates": rows, "created_at": utc_now()}
    write_json(out, record)
    return record


def _shared_b2(root: Path) -> tuple[dict, Path, Path]:
    """Return the shared B2-1 selection record, its path and the selected adapter directory."""
    path = selection_record_path(root, *SHARED_B2)
    if not path.is_file():
        raise ValueError("B2-1 seed-17 selection record is missing; select the shared B2-1 checkpoint first")
    record = verify_selection_record(root, path)
    return record, path, (root / record["selected_checkpoint"]).resolve()


def materialize(root: Path, arm: str, seed: int, out: Path, *, references_manifest: Path,
                rubrics: Path | None = None) -> dict:
    """Write experiment.json, model.json, rubric_bank.json and materialization.json for one run.

    Args: arm/seed: campaign identity; references_manifest: the single shared train
        reference release; rubrics: the frozen RRD bank that generated those references.
        Every step count is fixed by the template (B2-1 2,000, B2-2 4,000, RL 300).
    Raises: ValueError when a rule input is missing, unfinished or inconsistent.
    """
    from .experiment import load_inputs
    from .models.student.qwen import ModelConfig
    load_protocol(root)
    template = load_template(root, arm)
    if seed not in template["training_seeds"]:
        raise ValueError("seed is not one of the frozen training seeds")
    if out.exists() and any(out.iterdir()):
        raise ValueError("materialization output must be new and empty")
    manifest = read_json(references_manifest)
    reference_rubric_hash = manifest.get("rubric_hash")
    if not isinstance(reference_rubric_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", reference_rubric_hash):
        raise ValueError("reference manifest lacks a rubric_hash")
    policy, taxonomy = load_inputs(root / "constitution/community_guidelines/policy.json",
                                   root / "constitution/community_guidelines/taxonomy.json")
    if manifest.get("policy_hash") != policy.content_hash:
        raise ValueError("reference release was generated under a different constitution")
    config = dict(template["experiment"], seed=seed)
    if not isinstance(config.get("max_steps"), int):
        raise ValueError("campaign templates must fix max_steps")
    record = {"schema_version": "materialization-v1", "arm": arm, "seed": seed,
              "protocol_sha256": protocol_sha256(root),
              "template_sha256": file_hash(root / "configs/experiments/campaign" / f"{arm}.json"),
              "references_manifest": relative(root, references_manifest),
              "references_manifest_sha256": file_hash(references_manifest),
              "shared_teacher_reference_hash": reference_rubric_hash, "created_at": utc_now()}
    if template["reward_bank"] != "rrd":
        raise ValueError("every campaign arm uses the frozen RRD bank")
    if rubrics is None:
        raise ValueError(f"{arm} requires --rubrics with the frozen RRD bank")
    bank = RubricBank.model_validate(read_json(rubrics))
    if bank.is_fixture or bank.rubric_source != "rrd" or bank.content_hash != reference_rubric_hash:
        raise ValueError("--rubrics must be the RRD bank that generated the shared references")
    references_path = references_manifest.parent / "references.jsonl"
    references = [AIReference.model_validate(row) for row in read_jsonl(references_path)]
    if (not references or manifest.get("accepted") != len(references)
            or any(r.is_mock or r.query.is_fixture_query or r.query.split != "train"
                   or r.policy_hash != policy.content_hash or r.rubric_hash != bank.content_hash
                   or r.dataset_hash != manifest.get("dataset_hash") for r in references)):
        raise ValueError("shared references must be a nonempty real train release matching its manifest and bank")
    # Bind actual accepted answers, not only a manifest that could accompany another file.
    record["references_hash"] = digest([r.model_dump() for r in references])
    record["references_sha256"] = file_hash(references_path)
    record["rubric_bank_source"] = relative(root, rubrics)
    profile = read_json(root / template["model_profile"])
    if config["initialization"] == "B2":
        b2_record, b2_path, adapter = _shared_b2(root)
        profile["adapter_path"] = str(adapter)
        record["shared_b2"] = {"selection_record": relative(root, b2_path),
                               "selection_record_sha256": file_hash(b2_path),
                               "selected_checkpoint": b2_record["selected_checkpoint"],
                               "adapter_hash": b2_record["adapter_hash"]}
    else:
        profile["adapter_path"] = None
    experiment = ExperimentConfig.model_validate(config)
    model = ModelConfig.model_validate(profile)
    write_json(out / "experiment.json", experiment)
    write_json(out / "model.json", model)
    write_json(out / "rubric_bank.json", bank)
    record.update(experiment_hash=digest(experiment), model_profile_hash=digest(model), rubric_hash=bank.content_hash,
                  rubric_source=bank.rubric_source,
                  files_sha256={name: file_hash(out / name) for name in ("experiment.json", "model.json", "rubric_bank.json")})
    write_json(out / "materialization.json", record)
    return record


def campaign_scope(protocol: dict) -> dict[str, list[int]] | None:
    """Return the executed (arm -> seeds) subset of protocol.campaign_scope, or None for all.

    The scope only drops runs; templates, seeds, steps and every recipe value stay frozen.
    Seeds are returned in training_seeds order. Raises ValueError for unknown arms, empty
    or duplicate seed lists, seeds outside training_seeds, or a scope that omits the shared
    B2-1 seed-17 run while any RL arm (initialized from its selection) is included.
    """
    scope = protocol.get("campaign_scope")
    if scope is None:
        return None
    seeds = protocol["training_seeds"]
    if not isinstance(scope, dict) or not scope:
        raise ValueError("campaign_scope must map campaign arms to seed lists")
    result = {}
    for arm, chosen in scope.items():
        if arm not in SFT_ARMS + RL_ARMS:
            raise ValueError(f"campaign_scope names an unknown campaign arm: {arm}")
        if (not isinstance(chosen, list) or not chosen or len(set(chosen)) != len(chosen)
                or any(type(seed) is not int or seed not in seeds for seed in chosen)):
            raise ValueError(f"campaign_scope seeds for {arm} must be distinct protocol training_seeds")
        result[arm] = [seed for seed in seeds if seed in chosen]
    arm, seed = SHARED_B2
    if any(name in RL_ARMS for name in result) and seed not in result.get(arm, []):
        raise ValueError("campaign_scope must include B2-1 seed 17; its selection initializes every RL arm")
    return result


def arm_seeds(protocol: dict, arm: str) -> list[int]:
    """Return the training seeds executed for one trained arm under campaign_scope."""
    scope = campaign_scope(protocol)
    if scope is None:
        return list(protocol["training_seeds"])
    return scope.get(arm, [])


def campaign_plan(root: Path) -> list[dict]:
    """Return the dependency-ordered run list implied by the frozen protocol.

    B2-1 runs first because its seed-17 selection initializes every RL arm; B2-2 trains
    from the base with fixed steps and depends on nothing. With protocol.campaign_scope
    only the listed (arm, seed) runs are returned, in the same order; without it all
    arms and training seeds are returned.
    """
    protocol = load_protocol(root)
    seeds = protocol["training_seeds"]
    scope = campaign_scope(protocol)
    order = [(arm, s) for arm in SFT_ARMS + RL_ARMS for s in seeds
             if scope is None or s in scope.get(arm, [])]
    return [{"arm": arm, "seed": seed, "requires": [] if arm in SFT_ARMS else ["B2-1/seed-17 selection"],
             "max_steps": protocol["main_experiment_steps"][arm],
             "inputs": f"outputs/campaign/{arm}/seed-{seed}/inputs", "run": f"outputs/campaign/{arm}/seed-{seed}/run",
             "selection_record": f"results/selection/{arm}/seed-{seed}/selection_record.json"}
            for arm, seed in order]


def checkpoint_profile(root: Path, checkpoint: Path, out: Path, *, selection_record: Path | None = None) -> dict:
    """Write a Student profile whose adapter is one verified checkpoint (or final) directory.

    With selection_record, the checkpoint must be exactly the recorded selection; this is the
    only supported way to build a final-test profile.
    """
    from .models.student.qwen import ModelConfig
    from .training.checkpoints import artifact_hashes, verify_checkpoint
    checkpoint = Path(checkpoint).resolve()
    lock = read_json(checkpoint.parent / "training_lock.json")
    if (checkpoint / "checkpoint_manifest.json").is_file():
        verify_checkpoint(checkpoint, digest(lock))
    elif checkpoint.name == "final":
        completion = read_json(checkpoint.parent / "completion.json")
        if completion.get("final_files_sha256") != artifact_hashes(checkpoint):
            raise ValueError("final adapter bytes differ from completion.json")
    else:
        raise ValueError("adapter must be a checkpoint-N or final directory of a training run")
    if selection_record is not None:
        verify_selection_record(root, selection_record, adapter_path=checkpoint)
    if out.exists():
        raise ValueError("profile already exists; choose a new path")
    profile = ModelConfig.model_validate({**lock["model"], "adapter_path": str(checkpoint)})
    write_json(out, profile)
    return {"profile": str(out), "adapter_hash": digest(artifact_hashes(checkpoint)), "training_lock_hash": digest(lock)}


def dumps(value) -> str:
    """Pretty JSON for CLI output."""
    return json.dumps(value, indent=2, ensure_ascii=False)
