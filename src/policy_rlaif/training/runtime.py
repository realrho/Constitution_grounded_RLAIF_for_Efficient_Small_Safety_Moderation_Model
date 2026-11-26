"""External-GPU SFT and single-device DAPO with LoRA, audited sampling, and resume."""
from __future__ import annotations

import math
import random
import time
from pathlib import Path
from ..io import append_jsonl, check_leakage, read_json, write_json
from ..schemas import AIReference, ExperimentConfig, digest
from ..models.teacher import student_prompt
from .dapo import token_loss
from .groups import group_advantages, is_informative
from .checkpoints import artifact_hashes, publish_checkpoint, reconcile_metrics, verify_checkpoint


from ..models.student.qwen import ModelConfig, load_student


def _prompt_tokens(tokenizer, reference: AIReference, device, limit: int):
    """Apply the pinned chat template with thinking disabled and reject implicit truncation."""
    tokens = tokenizer.apply_chat_template([{"role": "user", "content": student_prompt(reference.query, reference.context)}],
        tokenize=True, add_generation_prompt=True, enable_thinking=False,
        return_tensors="pt", return_dict=False).to(device)
    if tokens.shape[1] > limit:
        raise ValueError("Student prompt (constitution context) exceeds max_prompt_length; select context explicitly")
    return tokens


def _completion_log_probs(model, sequence, prompt_length: int):
    """Return next-token log probabilities aligned to every completion token including EOS."""
    import torch
    # Avoid allocating prompt_length x vocabulary logits for the long policy context.
    completion_length = sequence.shape[1] - prompt_length
    logits = model(input_ids=sequence, attention_mask=torch.ones_like(sequence), use_cache=False,
                   logits_to_keep=completion_length + 1).logits[:, :-1].float()
    labels = sequence[:, prompt_length:]
    return logits.log_softmax(-1).gather(-1, labels.unsqueeze(-1)).squeeze(0).squeeze(-1)


def _generate_group(model, tokenizer, prompt, group_size: int, device) -> dict:
    """Sample all group candidates in one generate call with the model's rollout config.

    Uses num_return_sequences=group_size with the unchanged rollout_generation_config
    (unfiltered temperature-one sampling). Each candidate is cut after its first EOS so
    batch padding is never scored or trained on; a candidate without EOS keeps the full
    cap and stays truncated. Returns per-candidate [1, prompt+completion] sequences in
    sample order and the call's wall time divided by group_size.
    """
    import torch
    from ..models.student.qwen import trim_at_eos
    torch.cuda.synchronize(device)
    started = time.perf_counter()
    with torch.no_grad():
        generated = model.generate(input_ids=prompt, attention_mask=torch.ones_like(prompt),
                                   num_return_sequences=group_size)
    torch.cuda.synchronize(device)
    seconds = time.perf_counter() - started
    if generated.shape[0] != group_size:
        raise RuntimeError("group generation returned an unexpected number of candidates")
    width = prompt.shape[1]
    sequences = []
    for index in range(group_size):
        completion, _ = trim_at_eos([int(token) for token in generated[index, width:]], tokenizer.eos_token_id)
        tail = torch.tensor([completion], dtype=prompt.dtype, device=prompt.device)
        sequences.append(torch.cat((prompt, tail), dim=1))
    return {"sequences": sequences, "seconds_per_candidate": seconds / group_size}


def validate_training_request(references: list[AIReference], experiment: ExperimentConfig,
                              model_config: ModelConfig, reward, policy_release: dict | None) -> None:
    """Validate training artifacts without importing torch or allocating model weights.

    Args: references: Frozen train silver; experiment/model_config: Execution profiles;
        reward: Bound evaluator; policy_release: Manifest of the approved_frozen constitution bundle.
    Raises: ValueError for incompatible identities, fixtures, leakage or unsupported modes.
        The CLI additionally validates the constitution bundle hashes and approval status.
    """
    import os
    model_config.validate_ready()
    if (not policy_release or policy_release.get("policy_hash") != reward.policy.content_hash
            or policy_release.get("training_approved") is not True or not policy_release.get("reviewers")
            or policy_release.get("status") != "approved_frozen"):
        raise ValueError("constitution release must be approved_frozen, training_approved and match this constitution hash")
    if experiment.backend != "torch" or experiment.model != model_config.model or experiment.model_revision != model_config.revision:
        raise ValueError("experiment and model profile identities must match (backend=torch)")
    if int(os.environ.get("WORLD_SIZE", "1")) != 1 or experiment.beta != 0:
        raise ValueError("external runtime currently supports one process and beta=0")
    if not references or any(r.is_mock or r.query.is_fixture_query or r.query.split != "train" for r in references):
        raise ValueError("training requires non-mock, non-fixture TRAIN references")
    if reward.bank.is_fixture or reward.policy.is_fixture or reward.taxonomy.is_fixture:
        raise ValueError("research training cannot use fixture artifacts")
    if reward.config != experiment:
        raise ValueError("reward and training configuration mismatch")
    if experiment.initialization == "B2" and not model_config.adapter_path:
        raise ValueError("B2 initialization requires the shared B2-1 adapter_path")
    if experiment.initialization == "base" and model_config.adapter_path:
        raise ValueError("base initialization cannot load a B2 adapter")
    if not model_config.use_lora:
        raise ValueError("the supported training runtime requires LoRA for verifiable checkpoint resume")
    if model_config.dtype == "float16":
        raise ValueError("training requires bfloat16 or float32; float16 scaling is not implemented")
    check_leakage([r.query for r in references])
    families = set(reward.bank.construction_family_ids)
    texts = set(reward.bank.provenance.get("construction_text_hashes", []))
    if any(r.query.family_id in families or digest(r.query.text) in texts for r in references):
        raise ValueError("training overlaps RRD construction data")
    identities = {(r.dataset_hash, r.policy_hash, r.rubric_hash, r.taxonomy_hash,
                   r.teacher_model, r.teacher_revision, r.prompt_version,
                   r.served_precision, r.quantization, r.kv_cache_dtype, r.vllm_version) for r in references}
    if len(identities) != 1:
        raise ValueError("mixed reference provenance")
    import re
    from ..constitution import TextContextRenderer
    renderer = TextContextRenderer(reward.taxonomy)
    for reference in references:
        if ((reference.served_precision, reference.quantization, reference.kv_cache_dtype)
                != ("fp8_dynamic_w8", "fp8", "bf16") or not reference.vllm_version
                or reference.vllm_version in {"TBU", "TBD"}):
            raise ValueError("references require fixed Teacher precision and actual vLLM identity")
        if not re.fullmatch(r"[0-9a-f]{40}", reference.teacher_revision):
            raise ValueError("references require an immutable Teacher revision")
        if reference.context != renderer.render(reward.policy, reference.context.clause_ids,
                                                 reference.context.retrieval_metadata):
            raise ValueError("reference context differs from its frozen policy and retrieval selection")
        reward.evaluate(reference.output.model_dump_json(), reference)


def rollout_generation_config(tokenizer, max_tokens: int):
    """Return unfiltered, temperature-one sampling matching the raw-softmax RL loss.

    Args: tokenizer: EOS/padding IDs; max_tokens: Completion cap.
    Returns: Fresh HF GenerationConfig. Assign it to the model before generation so
        unset fields cannot inherit model-card sampling filters or repetition penalties.
    """
    from transformers import GenerationConfig
    return GenerationConfig(do_sample=True, temperature=1.0, top_k=0, top_p=1.0,
        min_p=0.0, typical_p=1.0, repetition_penalty=1.0, max_new_tokens=max_tokens,
        eos_token_id=tokenizer.eos_token_id, pad_token_id=tokenizer.pad_token_id,
        bos_token_id=tokenizer.bos_token_id, use_cache=True)


def _prune_previous_checkpoint(output: Path, previous_step: int, interval: int | None, lock_hash: str) -> None:
    """Remove the prior checkpoint unless it is on the retention grid; log its manifest first.

    Called only after a newer checkpoint is published, so the latest resumable state always
    remains. Retained checkpoints are the validation-selection candidates of the protocol.
    """
    if interval is None or previous_step < 1 or previous_step % interval == 0:
        return
    import shutil
    previous = output / f"checkpoint-{previous_step}"
    if not previous.is_dir():
        return
    manifest = verify_checkpoint(previous, lock_hash)
    append_jsonl(output / "checkpoint_pruning.jsonl", {"step": previous_step, "lock_hash": lock_hash,
                 "retention_interval": interval, "files_sha256": manifest["files_sha256"]})
    shutil.rmtree(previous)


def train_external(references: list[AIReference], experiment: ExperimentConfig,
                   model_config: ModelConfig, reward, output: Path, resume: Path | None = None,
                   policy_release: dict | None = None, stop_after_step: int | None = None) -> Path:
    """Run single-device LoRA SFT/DAPO, preserving sampling costs and verified resume state.

    Args: references/experiment/model_config/reward/policy_release: Validated frozen inputs;
        output: Empty new run or matching existing run; resume: Latest complete checkpoint;
        stop_after_step: Optional absolute update boundary for a controlled resume smoke test.
    Returns: Final adapter directory, or the checkpoint at a requested early stop.
    Raises: ValueError for changed inputs/checkpoints; RuntimeError for exhausted sampling
        or nonfinite loss/gradients. A paused/failed run never writes completion.json.
    """
    import platform
    from importlib.metadata import version
    from ..pipeline import file_hash
    import torch

    validate_training_request(references, experiment, model_config, reward, policy_release)
    if stop_after_step is not None and not 1 <= stop_after_step <= experiment.max_steps:
        raise ValueError("stop_after_step must be within the locked training step budget")
    libraries = {name: version(name) for name in
                 ("torch", "transformers", "peft", "numpy", "pydantic", "accelerate", "tokenizers", "safetensors")}
    if model_config.quantization == "nf4":
        libraries["bitsandbytes"] = version("bitsandbytes")
    source_root = Path(__file__).resolve().parents[1]
    lock = {"experiment": experiment.model_dump(), "model": model_config.model_dump(), "libraries": libraries,
            "references_hash": digest([r.model_dump() for r in references]), "rubric_hash": reward.bank.content_hash,
            "policy_release_hash": digest(policy_release), "python": platform.python_version(),
            "source_hashes": {p.relative_to(source_root).as_posix(): file_hash(p) for p in sorted(source_root.rglob("*.py"))},
            "sampling": "unfiltered_softmax_temperature_1", "cuda_version": torch.version.cuda}
    if model_config.adapter_path:
        lock["adapter_hashes"] = artifact_hashes(Path(model_config.adapter_path))
    output.mkdir(parents=True, exist_ok=True)
    if (output / "training_lock.json").exists():
        if resume is None or read_json(output / "training_lock.json") != lock:
            raise ValueError("existing training run requires matching inputs and explicit resume")
    elif resume is not None or any(output.iterdir()):
        raise ValueError("new training output must be empty; resume requires a lock")
    if resume is not None and not resume.resolve().is_relative_to(output.resolve()):
        raise ValueError("resume checkpoint must be inside the same run")
    if resume is not None:
        completed = [p for p in output.glob("checkpoint-*") if (p / "checkpoint_manifest.json").is_file()]
        latest = max(completed, key=lambda p: int(p.name.split("-")[-1]), default=None)
        if latest is None or latest.resolve() != resume.resolve():
            raise ValueError("resume requires the latest completed checkpoint; fork a new run for an older state")
        manifest = verify_checkpoint(resume, digest(lock))
        if manifest["step"] != int(resume.name.split("-")[-1]):
            raise ValueError("checkpoint directory and recorded step disagree")
        if manifest["step"] >= (stop_after_step or experiment.max_steps):
            raise ValueError("resume must perform at least one additional update within the locked budget")
        reconcile_metrics(output, resume)
        if (experiment.max_budget_tokens is not None
                and read_json(resume / "update_metrics.json").get("cumulative_budget_tokens", 0) >= experiment.max_budget_tokens):
            raise ValueError("the locked token budget is already exhausted")
    write_json(output / "training_lock.json", lock)
    torch.manual_seed(experiment.seed)
    torch.cuda.manual_seed_all(experiment.seed)
    randomizer = random.Random(experiment.seed)
    loading = model_config.model_copy(update={"adapter_path": str(resume)}) if resume and model_config.use_lora else model_config
    model, tokenizer = load_student(loading)
    if experiment.method == "rl":
        if any((isinstance(module, torch.nn.Dropout) and module.p != 0)
               or getattr(module, "attention_dropout", 0) != 0 for module in model.modules()):
            raise ValueError("RL requires zero dropout so rollout and update probabilities agree")
        # Reset the inherited generation config, not only temperature: HF merges unset fields.
        model.generation_config = rollout_generation_config(tokenizer, experiment.max_completion_length)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=experiment.learning_rate)
    start_step = 0
    if resume:
        state = torch.load(resume / "optimizer_rng.pt", map_location="cpu", weights_only=True)
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["torch_rng"])
        torch.cuda.set_rng_state_all(state["cuda_rng"])
        randomizer.setstate(state["python_rng"])
        start_step = state["step"]
        if state["lock_hash"] != digest(lock) or state["step"] != manifest["step"]:
            raise ValueError("checkpoint belongs to a different training lock")
    cumulative_budget = read_json(resume / "update_metrics.json").get("cumulative_budget_tokens", 0) if resume else 0
    ledger_path = output / "rollouts.jsonl"
    metrics_path = output / "training_metrics.jsonl"
    device = next(model.parameters()).device
    from uuid import uuid4
    session_id = uuid4().hex

    def append(path: Path, value: dict) -> None:
        """Append one flushed audit record so failures preserve attempted generation cost."""
        append_jsonl(path, {"session_id": session_id, **value})

    append(output / "sessions.jsonl", {"start_step": start_step, "resume": str(resume) if resume else None})
    for step in range(start_step, experiment.max_steps):
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)
        step_started = time.perf_counter()
        informative_attempts = informative_accepted = 0
        all_tokens = signal_tokens = 0
        processed_prompt = processed_completion = forward_tokens = backward_tokens = 0
        generated_tokens = truncated_count = candidate_count = 0
        cap_hit, filled_uniform = False, 0
        optimizer.zero_grad(set_to_none=True)
        if experiment.method == "sft":
            model.train()
            reference = references[randomizer.randrange(len(references))]
            prompt = _prompt_tokens(tokenizer, reference, device, experiment.max_prompt_length)
            completion = tokenizer.encode(reference.output.model_dump_json(), add_special_tokens=False) + [tokenizer.eos_token_id]
            if len(completion) > experiment.max_completion_length:
                raise ValueError("reference completion exceeds max_completion_length")
            sequence = torch.cat((prompt, torch.tensor([completion], device=device)), dim=1)
            loss = -_completion_log_probs(model, sequence, prompt.shape[1]).mean()
            loss.backward()
            forward_tokens = backward_tokens = int(sequence.shape[1])
            processed_prompt, processed_completion = 2 * int(prompt.shape[1]), 2 * len(completion)
            append(ledger_path, {"step": step, "query_id": reference.query.query_id,
                "method": "sft", "prompt_tokens": prompt.shape[1], "completion_tokens": len(completion)})
            attempted = accepted = 1
            batch_reward = None
        else:
            model.eval()  # Dropout must not change rollout log probabilities before the update.
            groups, pool, attempted, accepted = [], [], 0, 0
            uniform_count = math.ceil(experiment.target_groups * experiment.uniform_fraction)
            uniform_slots = set(randomizer.sample(range(experiment.target_groups), uniform_count))
            attempt_limit = experiment.max_attempted_groups * (2 if experiment.cap_policy == "fill_uniform" else 1)
            while accepted < experiment.target_groups and attempted < attempt_limit:
                if attempted == experiment.max_attempted_groups:
                    cap_hit = True
                    if pool:
                        while accepted < experiment.target_groups:
                            selected_group = randomizer.choice(pool)
                            groups.extend(selected_group)
                            informative_accepted += int(any(value != 0 for _, value, _ in selected_group))
                            accepted += 1
                            filled_uniform += 1
                        break
                    # If every original attempt was truncated, allow one bounded refill phase.
                reference = references[randomizer.randrange(len(references))]
                prompt = _prompt_tokens(tokenizer, reference, device, experiment.max_prompt_length)
                group, rewards = [], []
                shared = None
                if model_config.rollout_group_generation:
                    shared = _generate_group(model, tokenizer, prompt, experiment.group_size, device)
                for candidate_index in range(experiment.group_size):
                    torch.cuda.synchronize(device)
                    generation_started = time.perf_counter()
                    with torch.no_grad():
                        if shared is None:
                            sequence = model.generate(input_ids=prompt, attention_mask=torch.ones_like(prompt))
                        else:
                            # Concurrent generation: generation_and_scoring_seconds below is this
                            # candidate's share of the group call (wall time / group_size) plus its
                            # own decode, reward and old-log-probability time.
                            sequence = shared["sequences"][candidate_index]
                        completion = sequence[0, prompt.shape[1]:]
                        truncated = int(completion[-1]) != tokenizer.eos_token_id
                        raw = tokenizer.decode(completion, skip_special_tokens=True)
                        breakdown = reward.evaluate(raw, reference)
                        old = _completion_log_probs(model, sequence, prompt.shape[1]).detach().cpu()
                    generated_tokens += len(completion)
                    candidate_count += 1
                    truncated_count += int(truncated)
                    processed_prompt += 2 * int(prompt.shape[1])
                    processed_completion += 2 * len(completion)
                    forward_tokens += 2 * int(sequence.shape[1])
                    rewards.append(breakdown.total)
                    group.append((sequence.cpu(), prompt.shape[1], old, not truncated))
                    torch.cuda.synchronize(device)
                    append(ledger_path, {"step": step, "attempt": attempted, "query_id": reference.query.query_id,
                        "candidate": candidate_index, "raw": raw, "reward": breakdown.model_dump(),
                        "completion_tokens": len(completion), "prompt_tokens": prompt.shape[1], "truncated": truncated,
                        "generation_and_scoring_seconds": time.perf_counter() - generation_started
                                                          + (shared["seconds_per_candidate"] if shared else 0.0)})
                values = group_advantages(rewards, experiment)
                informative_attempts += int(is_informative(rewards, experiment))
                useful = is_informative(rewards, experiment) and any(value != 0 and item[3] for value, item in zip(values, group))
                selected = (not experiment.dynamic_sampling or accepted in uniform_slots or useful
                            or attempted >= experiment.max_attempted_groups)
                # A group with no loss-bearing tokens can never fill an optimizer batch.
                selected = selected and any(item[3] for item in group)
                append(ledger_path, {"step": step, "attempt": attempted, "query_id": reference.query.query_id,
                    "group_selected": selected, "informative": useful, "rewards": rewards})
                if any(item[3] for item in group):
                    pool.append(list(zip(group, values, rewards)))
                if selected and attempted >= experiment.max_attempted_groups:
                    filled_uniform += 1
                attempted += 1
                if selected:
                    groups.extend((item, value, score) for item, value, score in zip(group, values, rewards))
                    informative_accepted += int(is_informative(rewards, experiment))
                    accepted += 1
            cap_hit = cap_hit or accepted != experiment.target_groups
            append(ledger_path, {"step": step, "cap_hit": cap_hit,
                                "filled_uniform_groups": filled_uniform, "attempted_groups": attempted})
            if accepted != experiment.target_groups:
                raise RuntimeError("dynamic sampling cap reached before a complete batch; all attempts were logged")
            denominator = sum(len(item[2]) for item, _, _ in groups if item[3])
            all_tokens = sum(len(item[2]) for item, _, _ in groups)
            signal_tokens = sum(len(item[2]) for item, value, _ in groups if item[3] and value != 0)
            loss_value = 0.0
            # Enable activation checkpointing for backward; verified zero dropout keeps the policy fixed.
            model.train()
            for (sequence, prompt_length, old, trainable), value, _ in groups:
                if not trainable:
                    continue
                current = _completion_log_probs(model, sequence.to(device), prompt_length)
                part = token_loss(current, old.to(device), value, torch.ones_like(current),
                                  experiment.epsilon_low, experiment.epsilon_high, denominator)
                part.backward()
                forward_tokens += int(sequence.shape[1])
                backward_tokens += int(sequence.shape[1])
                processed_prompt += 2 * prompt_length
                processed_completion += 2 * len(old)
                loss_value += float(part.detach())
            loss = torch.tensor(loss_value)
            batch_reward = sum(score for _, _, score in groups) / len(groups)
        gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        if not torch.isfinite(loss):
            raise RuntimeError("nonfinite training loss")
        optimizer.step()
        torch.cuda.synchronize(device)
        cumulative_budget += forward_tokens + backward_tokens
        metrics = {"cap_hit": cap_hit, "cap_hit_rate": float(cap_hit),
            "filled_uniform_groups": filled_uniform,
            "truncation_rate": truncated_count / candidate_count if candidate_count else 0.0,
            "generated_tokens_including_discarded": generated_tokens,
            "processed_prompt_tokens": processed_prompt, "processed_completion_tokens": processed_completion,
            "forward_tokens": forward_tokens, "backward_tokens": backward_tokens,
            "cumulative_budget_tokens": cumulative_budget,
            "budget_unit": "logical_sequence_token_passes_excluding_checkpoint_recomputation",
            "gpu_seconds": time.perf_counter() - step_started, "session_id": session_id, "step": step + 1, "loss": float(loss.detach()), "gradient_norm": float(gradient_norm),
            "reward": batch_reward, "attempted_groups": attempted, "accepted_groups": accepted,
            "peak_cuda_bytes": torch.cuda.max_memory_allocated(device),
            "zero_advantage_all_attempts_ratio": 1 - informative_attempts / attempted if experiment.method == "rl" else None,
            "zero_advantage_accepted_ratio": 1 - informative_accepted / accepted if experiment.method == "rl" else None,
            "loss_bearing_nonzero_advantage_token_ratio": signal_tokens / all_tokens if all_tokens else None}
        checkpoint = publish_checkpoint(model, tokenizer, optimizer, randomizer, output,
                                        step + 1, digest(lock), metrics, step_started)
        append_jsonl(metrics_path, read_json(checkpoint / "update_metrics.json"))
        _prune_previous_checkpoint(output, step, experiment.checkpoint_retention_interval, digest(lock))
        if experiment.max_budget_tokens is not None and cumulative_budget >= experiment.max_budget_tokens:
            write_json(output / "budget_stop.json", {"status": "token_budget_reached", "step": step + 1,
                "cumulative_budget_tokens": cumulative_budget, "max_budget_tokens": experiment.max_budget_tokens,
                "overshoot_tokens": cumulative_budget - experiment.max_budget_tokens,
                "checkpoint": checkpoint.name, "lock_hash": digest(lock)})
            return checkpoint
        if stop_after_step == step + 1 and stop_after_step < experiment.max_steps:
            write_json(output / "pause.json", {"status": "paused_after_checkpoint", "step": step + 1,
                       "lock_hash": digest(lock), "session_id": session_id})
            return checkpoint
    final = output / "final"
    model.save_pretrained(final)
    tokenizer.save_pretrained(final)
    write_json(output / "completion.json", {"status": "training_finished", "steps": experiment.max_steps,
               "lock_hash": digest(lock), "is_mock": False, "evaluation_completed": False,
               "final_files_sha256": artifact_hashes(final)})
    return final
