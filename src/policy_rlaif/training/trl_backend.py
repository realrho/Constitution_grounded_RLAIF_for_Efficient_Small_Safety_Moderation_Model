"""Pinned TRL SFT/GRPO backend; real optimization calls, with unsupported dynamic mode blocked."""
from importlib.metadata import version
from pathlib import Path
import re

from ..io import check_leakage, read_json, write_json
from ..rewards import ReferenceReward
from ..schemas import AIReference, ExperimentConfig, digest
from ..models.teacher import student_prompt
from ..pipeline import file_hash

PINS = {"trl": "0.25.1", "transformers": "4.57.3", "torch": "2.9.1",
        "datasets": "4.4.1", "accelerate": "1.12.0", "peft": "0.18.0"}


def validate_training_request(references: list[AIReference], config: ExperimentConfig) -> None:
    """Reject unsupported or contaminated training before model allocation; return None on success."""
    if config.backend != "trl":
        raise ValueError("real training requires backend=trl")
    if config.dynamic_sampling:
        raise NotImplementedError("TODO[GPU-DYNAMIC]: integrate reward-aware bounded resampling before "
                                  "GRPO advantage calculation and distributed batch assembly. "
                                  "CPU selector is tested; TRL dynamic integration is not implemented. "
                                  "Use dynamic_sampling=false for the explicit no-dynamic ablation.")
    if not re.fullmatch(r"[0-9a-f]{40}", config.model_revision or ""):
        raise ValueError("model_revision must be an immutable 40-character model commit SHA")
    if not references or any(r.query.split != "train" or r.is_mock or r.query.is_fixture_query for r in references):
        raise ValueError("training requires non-mock, non-fixture TRAIN references")
    check_leakage([r.query for r in references])
    identities = {(r.dataset_hash, r.policy_hash, r.rubric_hash, r.taxonomy_hash,
                   r.teacher_model, r.teacher_revision, r.prompt_version) for r in references}
    if len(identities) != 1:
        raise ValueError("mixed reference provenance")


class TRLBackend:
    """Full-parameter reference implementation; LoRA/QLoRA and distributed tuning are pending GPU work."""
    def __init__(self, reward: ReferenceReward):
        """Bind a frozen programmatic reward; no Teacher client is retained by training."""
        self.reward = reward

    def train(self, references: list[AIReference], config: ExperimentConfig,
              output: Path, resume: str | None = None) -> Path:
        """Call pinned SFTTrainer/GRPOTrainer.train, save checkpoint, and return model directory.

        Raises ValueError for contaminated/changed artifacts, NotImplementedError for dynamic
        sampling, and ImportError/version errors when the optional training stack is unavailable.
        GPU suitability is not inferred from successful imports. Resume must belong to this run.
        """
        validate_training_request(references, config)
        if self.reward.bank.is_fixture or self.reward.policy.is_fixture or self.reward.taxonomy.is_fixture:
            raise ValueError("research training cannot use fixture policy/rubric/taxonomy")
        if self.reward.config != config:
            raise ValueError("training and reward configuration mismatch")
        for reference in references:
            self.reward.evaluate(reference.output.model_dump_json(), reference)
        for package, expected in PINS.items():
            if version(package).split("+")[0] != expected:
                raise RuntimeError(f"expected {package}=={expected}; validate a new stack before changing pins")
        from datasets import Dataset
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from trl import GRPOConfig, GRPOTrainer, SFTConfig, SFTTrainer

        lock = {"config_hash": digest(config), "reference_hash": digest([r.model_dump() for r in references]),
                "policy_hash": self.reward.policy.content_hash, "rubric_hash": self.reward.bank.content_hash,
                "library_versions": PINS}
        model_path = Path(config.model)
        if model_path.is_dir():
            lock["local_checkpoint_files"] = {str(path.relative_to(model_path)): file_hash(path)
                                               for path in sorted(model_path.rglob("*")) if path.is_file()}
        lock_path = output / "training_lock.json"
        if lock_path.exists():
            if read_json(lock_path) != lock or resume is None:
                raise ValueError("existing training run requires matching artifacts and explicit --resume")
        elif resume is not None or (output.exists() and any(output.iterdir())):
            raise ValueError("resume/output must have a matching training_lock.json")
        if resume and not Path(resume).resolve().is_relative_to(output.resolve()):
            raise ValueError("resume checkpoint must be inside this locked run directory")
        if not lock_path.exists():
            write_json(lock_path, lock)
        tokenizer = AutoTokenizer.from_pretrained(config.model, revision=config.model_revision, trust_remote_code=False)
        if tokenizer.eos_token_id is None:
            raise ValueError("model tokenizer must define EOS")
        tokenizer.pad_token = tokenizer.pad_token or tokenizer.eos_token
        tokenizer.padding_side = "left"
        model = AutoModelForCausalLM.from_pretrained(config.model, revision=config.model_revision, trust_remote_code=False)
        rows = [{"prompt": student_prompt(r.query, r.context), "completion": r.output.model_dump_json(),
                 "query_id": r.query.query_id} for r in references]
        for row in rows:
            if len(tokenizer.encode(row["prompt"])) > config.max_prompt_length:
                raise ValueError("policy prompt exceeds budget; implicit policy truncation is forbidden")
            if len(tokenizer.encode(row["completion"])) + 1 > config.max_completion_length:
                raise ValueError("reference completion exceeds budget")
        common = dict(output_dir=str(output), max_steps=config.max_steps, learning_rate=config.learning_rate,
                      seed=config.seed, data_seed=config.seed, report_to="none", save_steps=max(1, config.max_steps // 2),
                      logging_steps=1, bf16=False, fp16=False)
        if config.method == "sft":
            arguments = SFTConfig(**common, max_length=config.max_prompt_length + config.max_completion_length,
                                  per_device_train_batch_size=1, completion_only_loss=True, packing=False)
            trainer = SFTTrainer(model=model, args=arguments, processing_class=tokenizer,
                                 train_dataset=Dataset.from_list([{k: r[k] for k in ("prompt", "completion")} for r in rows]))
        else:
            by_id = {r.query.query_id: r for r in references}

            def reward_function(completions: list, query_id: list[str], **kwargs) -> list[float]:
                """Score aligned current-policy completions using immutable references; no model calls."""
                if len(completions) != len(query_id):
                    raise ValueError("TRL completion/reference group alignment mismatch")
                return [self.reward.evaluate(completion, by_id[key]).total for completion, key in zip(completions, query_id)]

            arguments = GRPOConfig(**common, loss_type="dapo", epsilon=config.epsilon_low,
                                   epsilon_high=config.epsilon_high, beta=config.beta, scale_rewards="group",
                                   num_generations=config.group_size, per_device_train_batch_size=config.group_size,
                                   max_prompt_length=config.max_prompt_length, max_completion_length=config.max_completion_length,
                                   mask_truncated_completions=True, use_vllm=False, temperature=1.0,
                                   num_iterations=1)
            trainer = GRPOTrainer(model=model, args=arguments, processing_class=tokenizer,
                                  reward_funcs=reward_function,
                                  train_dataset=Dataset.from_list([{k: r[k] for k in ("prompt", "query_id")} for r in rows]))
        trainer.train(resume_from_checkpoint=resume)
        final = output / "final"
        trainer.save_model(str(final))
        tokenizer.save_pretrained(str(final))
        trainer.save_state()
        write_json(output / "completion.json", {"status": "training_finished", "config_hash": digest(config),
                                                "gpu_validation": "requires_independent_runtime_review", "is_mock": False})
        return final
