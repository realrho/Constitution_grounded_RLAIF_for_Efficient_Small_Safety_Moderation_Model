"""External-GPU SFT and single-device DAPO with LoRA, audited sampling, and resume."""
from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path
from ..io import check_leakage, read_json, write_json, write_jsonl
from ..schemas import AIReference, ExperimentConfig, digest
from ..models.teacher import student_prompt
from .dapo import advantages, token_loss


from ..models.student.qwen import ModelConfig, load_student


def _prompt_tokens(tokenizer, reference: AIReference, device, limit: int):
    """Apply the pinned chat template with thinking disabled and reject implicit truncation."""
    tokens = tokenizer.apply_chat_template([{"role": "user", "content": student_prompt(reference.query, reference.context)}],
        tokenize=True, add_generation_prompt=True, enable_thinking=False,
        return_tensors="pt", return_dict=False).to(device)
    if tokens.shape[1] > limit:
        raise ValueError("policy prompt exceeds max_prompt_length; select context explicitly")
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


def train_external(references: list[AIReference], experiment: ExperimentConfig,
                   model_config: ModelConfig, reward, output: Path, resume: Path | None = None,
                   policy_release: dict | None = None) -> Path:
    """Run real SFT or DAPO updates with bounded sampling and complete rollout accounting.

    This backend supports one process/device, beta=0, one policy update per rollout
    batch, token-level normalization and asymmetric clipping. Dynamic sampling is
    performed after actual reward computation, with fixed uniform slots and a cap.
    Returns: final model/adapter path. Saves optimizer/RNG state for exact-input resume.
    Raises: ValueError for provenance/configuration errors; RuntimeError for exhausted
        sampling or nonfinite loss/gradients. No completion record is written on failure.
    """
    import os
    from importlib.metadata import version
    from ..pipeline import file_hash

    model_config.validate_ready()
    if (not policy_release or policy_release.get("policy_hash") != reward.policy.content_hash
            or policy_release.get("training_approved") is not True or not policy_release.get("reviewers")
            or policy_release.get("status") != "approved_frozen"):
        raise ValueError("policy review is TBU: supply an approved release matching this policy")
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
    if experiment.method == "rl" and experiment.initialization == "B2" and not model_config.adapter_path:
        raise ValueError("B3/B4 must specify the same B2 adapter_path")
    check_leakage([r.query for r in references])
    families = set(reward.bank.construction_family_ids)
    texts = set(reward.bank.provenance.get("construction_text_hashes", []))
    if any(r.query.family_id in families or digest(r.query.text) in texts for r in references):
        raise ValueError("training overlaps RRD construction data")
    identities = {(r.dataset_hash, r.policy_hash, r.rubric_hash, r.taxonomy_hash, r.teacher_model, r.teacher_revision) for r in references}
    if len(identities) != 1:
        raise ValueError("mixed reference provenance")
    for reference in references:
        reward.evaluate(reference.output.model_dump_json(), reference)
    libraries = {name: version(name) for name in ("torch", "transformers", "peft", "numpy")}
    lock = {"experiment": experiment.model_dump(), "model": model_config.model_dump(), "libraries": libraries,
            "references_hash": digest([r.model_dump() for r in references]), "rubric_hash": reward.bank.content_hash,
            "policy_release_hash": digest(policy_release)}
    if model_config.adapter_path:
        lock["adapter_hashes"] = {str(p.relative_to(model_config.adapter_path)): file_hash(p)
                                  for p in sorted(Path(model_config.adapter_path).rglob("*")) if p.is_file()}
    output.mkdir(parents=True, exist_ok=True)
    if (output / "training_lock.json").exists():
        if resume is None or read_json(output / "training_lock.json") != lock:
            raise ValueError("existing training run requires matching inputs and explicit resume")
    elif resume is not None or any(output.iterdir()):
        raise ValueError("new training output must be empty; resume requires a lock")
    if resume is not None and not resume.resolve().is_relative_to(output.resolve()):
        raise ValueError("resume checkpoint must be inside the same run")
    if resume is not None:
        completed = [p for p in output.glob("checkpoint-*") if (p / "optimizer_rng.pt").is_file()]
        latest = max(completed, key=lambda p: int(p.name.split("-")[-1]), default=None)
        if latest is None or latest.resolve() != resume.resolve():
            raise ValueError("resume requires the latest completed checkpoint; fork a new run for an older state")
    write_json(output / "training_lock.json", lock)
    import torch
    torch.manual_seed(experiment.seed)
    torch.cuda.manual_seed_all(experiment.seed)
    randomizer = random.Random(experiment.seed)
    loading = model_config.model_copy(update={"adapter_path": str(resume)}) if resume and model_config.use_lora else model_config
    if resume and not model_config.use_lora:
        raise ValueError("resume currently requires LoRA; full-parameter resume is not supported")
    model, tokenizer = load_student(loading)
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=experiment.learning_rate)
    start_step = 0
    if resume:
        state = torch.load(resume / "optimizer_rng.pt", map_location="cpu", weights_only=True)
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["torch_rng"])
        torch.cuda.set_rng_state_all(state["cuda_rng"])
        randomizer.setstate(state["python_rng"])
        start_step = state["step"]
        if state["lock_hash"] != digest(lock):
            raise ValueError("checkpoint belongs to a different training lock")
    ledger_path = output / "rollouts.jsonl"
    metrics_path = output / "training_metrics.jsonl"
    device = next(model.parameters()).device
    from uuid import uuid4
    session_id = uuid4().hex

    def append(path: Path, value: dict) -> None:
        """Append one flushed audit record so failures preserve attempted generation cost."""
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"session_id": session_id, **value}, ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()

    append(output / "sessions.jsonl", {"start_step": start_step, "resume": str(resume) if resume else None})
    for step in range(start_step, experiment.max_steps):
        torch.cuda.synchronize(device)
        step_started = time.perf_counter()
        informative_attempts = informative_accepted = 0
        all_tokens = signal_tokens = 0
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
            attempted = accepted = 1
            batch_reward = None
        else:
            model.eval()  # Dropout must not change rollout log probabilities before the update.
            groups, attempted, accepted = [], 0, 0
            uniform_count = math.ceil(experiment.target_groups * experiment.uniform_fraction)
            uniform_slots = set(randomizer.sample(range(experiment.target_groups), uniform_count))
            while accepted < experiment.target_groups and attempted < experiment.max_attempted_groups:
                reference = references[randomizer.randrange(len(references))]
                prompt = _prompt_tokens(tokenizer, reference, device, experiment.max_prompt_length)
                group, rewards = [], []
                for candidate_index in range(experiment.group_size):
                    torch.cuda.synchronize(device)
                    generation_started = time.perf_counter()
                    with torch.no_grad():
                        sequence = model.generate(input_ids=prompt, attention_mask=torch.ones_like(prompt),
                            do_sample=True, temperature=1.0, max_new_tokens=experiment.max_completion_length,
                            pad_token_id=tokenizer.pad_token_id, eos_token_id=tokenizer.eos_token_id,
                            use_cache=True)
                        completion = sequence[0, prompt.shape[1]:]
                        truncated = int(completion[-1]) != tokenizer.eos_token_id
                        raw = tokenizer.decode(completion, skip_special_tokens=True)
                        breakdown = reward.evaluate(raw, reference)
                        old = _completion_log_probs(model, sequence, prompt.shape[1]).detach().cpu()
                    rewards.append(breakdown.total)
                    group.append((sequence.cpu(), prompt.shape[1], old, not truncated))
                    torch.cuda.synchronize(device)
                    append(ledger_path, {"step": step, "attempt": attempted, "query_id": reference.query.query_id,
                        "candidate": candidate_index, "raw": raw, "reward": breakdown.model_dump(),
                        "completion_tokens": len(completion), "prompt_tokens": prompt.shape[1], "truncated": truncated,
                        "generation_and_scoring_seconds": time.perf_counter() - generation_started})
                group_advantages = advantages(rewards, experiment.variance_threshold)
                informative_attempts += int(any(value != 0 for value in group_advantages))
                useful = any(value != 0 and item[3] for value, item in zip(group_advantages, group))
                selected = (not experiment.dynamic_sampling or accepted in uniform_slots or useful)
                # A group with no loss-bearing tokens can never fill an optimizer batch.
                selected = selected and any(item[3] for item in group)
                append(ledger_path, {"step": step, "attempt": attempted, "query_id": reference.query.query_id,
                    "group_selected": selected, "informative": useful, "rewards": rewards})
                attempted += 1
                if selected:
                    groups.extend((item, value, score) for item, value, score in zip(group, group_advantages, rewards))
                    informative_accepted += int(any(value != 0 for value in group_advantages))
                    accepted += 1
            if accepted != experiment.target_groups:
                raise RuntimeError("dynamic sampling cap reached before a complete batch; all attempts were logged")
            denominator = sum(len(item[2]) for item, _, _ in groups if item[3])
            all_tokens = sum(len(item[2]) for item, _, _ in groups)
            signal_tokens = sum(len(item[2]) for item, value, _ in groups if item[3] and value != 0)
            loss_value = 0.0
            for (sequence, prompt_length, old, trainable), value, _ in groups:
                if not trainable:
                    continue
                current = _completion_log_probs(model, sequence.to(device), prompt_length)
                part = token_loss(current, old.to(device), value, torch.ones_like(current),
                                  experiment.epsilon_low, experiment.epsilon_high, denominator)
                part.backward()
                loss_value += float(part.detach())
            loss = torch.tensor(loss_value)
            batch_reward = sum(score for _, _, score in groups) / len(groups)
        gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        if not torch.isfinite(loss):
            raise RuntimeError("nonfinite training loss")
        optimizer.step()
        checkpoint = output / f"checkpoint-{step + 1}"
        model.save_pretrained(checkpoint)
        tokenizer.save_pretrained(checkpoint)
        torch.save({"optimizer": optimizer.state_dict(), "torch_rng": torch.get_rng_state(),
                    "cuda_rng": torch.cuda.get_rng_state_all(), "python_rng": randomizer.getstate(),
                    "step": step + 1, "lock_hash": digest(lock)}, checkpoint / "optimizer_rng.pt.tmp")
        # The completed-checkpoint marker appears only after the entire state is durable.
        (checkpoint / "optimizer_rng.pt.tmp").replace(checkpoint / "optimizer_rng.pt")
        append(metrics_path, {"step": step + 1, "loss": float(loss.detach()), "gradient_norm": float(gradient_norm),
            "reward": batch_reward, "attempted_groups": attempted, "accepted_groups": accepted,
            "peak_cuda_bytes": torch.cuda.max_memory_allocated(device),
            "step_wall_seconds": time.perf_counter() - step_started,
            "zero_advantage_all_attempts_ratio": 1 - informative_attempts / attempted if experiment.method == "rl" else None,
            "zero_advantage_accepted_ratio": 1 - informative_accepted / accepted if experiment.method == "rl" else None,
            "loss_bearing_nonzero_advantage_token_ratio": signal_tokens / all_tokens if all_tokens else None})
    final = output / "final"
    model.save_pretrained(final)
    tokenizer.save_pretrained(final)
    write_json(output / "completion.json", {"status": "training_finished", "steps": experiment.max_steps,
               "lock_hash": digest(lock), "is_mock": False, "evaluation_completed": False})
    return final
