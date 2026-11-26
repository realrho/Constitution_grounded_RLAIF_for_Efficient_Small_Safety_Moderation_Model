"""Qwen-compatible Hugging Face Student loading and LoRA configuration."""
from pathlib import Path
from typing import Literal
from pydantic import Field
from ...schemas import Contract


class ModelConfig(Contract):
    """Local Hugging Face model settings, resolved only on the external experiment host."""

    model: str
    revision: str = "TBU"
    architecture: Literal["causal_lm", "image_text_to_text"] = "causal_lm"
    dtype: Literal["bfloat16", "float16", "float32"] = "bfloat16"
    quantization: Literal["none", "nf4"] = "none"
    adapter_path: str | None = None
    lora_rank: int = Field(default=16, ge=1)
    lora_alpha: int = Field(default=32, ge=1)
    lora_targets: list[str] = Field(default_factory=lambda: ["q_proj", "k_proj", "v_proj", "o_proj"])
    use_lora: bool = True
    device: str = "cuda:0"
    max_input_tokens: int = Field(default=16384, ge=1)
    max_output_tokens: int = Field(default=1024, ge=1)
    # Execution-only settings (amendment-2026-11-10-schedule-reduction). Defaults reproduce the
    # original one-query/one-candidate loops and are omitted from dumps, so existing profile
    # hashes do not change. Decoding rules (greedy evaluation, unfiltered RL sampling) are fixed.
    inference_batch_size: int = Field(default=1, ge=1, exclude_if=lambda value: value == 1)
    rollout_group_generation: bool = Field(default=False, exclude_if=lambda value: value is False)

    def validate_ready(self) -> None:
        """Reject unset revisions, unsupported CPU experiments, and incomplete adapters."""
        import re
        if "TBU" in self.model or not re.fullmatch(r"[0-9a-f]{40}", self.revision):
            raise ValueError("Fill model/revision before the experiment; revision must be an immutable commit SHA")
        if not self.device.startswith("cuda:"):
            raise ValueError("this experiment runtime requires one explicit CUDA device")
        if self.quantization == "nf4" and not self.use_lora:
            raise ValueError("NF4 training requires LoRA")
        if self.adapter_path is not None and ("TBU" in self.adapter_path or not Path(self.adapter_path).is_dir()):
            raise ValueError("Fill adapter_path with the shared B2-1 checkpoint directory")
        if self.adapter_path is not None:
            from ...io import read_json
            adapter = read_json(Path(self.adapter_path) / "adapter_config.json")
            if (adapter.get("base_model_name_or_path") != self.model or adapter.get("revision") != self.revision
                    or not (Path(self.adapter_path) / "adapter_model.safetensors").is_file()):
                raise ValueError("adapter must contain safetensors and match the pinned base model/revision")


def load_student(config: ModelConfig, trainable: bool = True):
    """Load a pinned model/tokenizer and optional LoRA adapter on one CUDA device.

    Returns: (model, tokenizer). Imports and weight downloads occur only here.
    Raises: ValueError for incomplete settings, missing CUDA, or unsupported target
        modules; dependency and remote-access errors propagate without fallback.
    """
    config.validate_ready()
    import torch
    from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer, BitsAndBytesConfig
    from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
    if not torch.cuda.is_available():
        raise ValueError("CUDA is unavailable on the experiment host")
    torch.cuda.set_device(config.device)
    if trainable and config.dtype == "float16":
        raise ValueError("training requires bfloat16 or float32; float16 scaling is not implemented")
    if config.dtype == "bfloat16" and not torch.cuda.is_bf16_supported():
        raise ValueError("this GPU does not support bfloat16; choose a supported explicit dtype")
    tokenizer = AutoTokenizer.from_pretrained(config.model, revision=config.revision, trust_remote_code=False)
    if tokenizer.eos_token_id is None:
        raise ValueError("model tokenizer needs an EOS token")
    tokenizer.pad_token = tokenizer.pad_token or tokenizer.eos_token
    factory = AutoModelForCausalLM if config.architecture == "causal_lm" else AutoModelForImageTextToText
    options = dict(revision=config.revision, trust_remote_code=False,
                   torch_dtype=getattr(torch, config.dtype), device_map={"": config.device})
    if config.quantization == "nf4":
        options["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=getattr(torch, config.dtype))
    model = factory.from_pretrained(config.model, **options)
    if trainable and config.quantization == "nf4":
        model = prepare_model_for_kbit_training(model)
    elif trainable:
        # Full-precision base: frozen embeddings must still pass gradients to LoRA layers
        # (prepare_model_for_kbit_training does this for NF4). Harmless with non-reentrant checkpoints.
        model.enable_input_require_grads()
    if config.adapter_path:
        model = PeftModel.from_pretrained(model, config.adapter_path, is_trainable=trainable)
    elif trainable and config.use_lora:
        model = get_peft_model(model, LoraConfig(r=config.lora_rank, lora_alpha=config.lora_alpha,
            lora_dropout=0.0, target_modules=config.lora_targets, task_type="CAUSAL_LM", revision=config.revision))
    if trainable:
        model.config.use_cache = False
        # Non-reentrant checkpointing propagates gradients through frozen embeddings.
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    return model, tokenizer


def left_pad(sequences: list[list[int]], pad_token_id: int) -> tuple[list[list[int]], list[list[int]]]:
    """Left-pad token rows to one length for batched decoder-only generation.

    Returns: (input_ids, attention_mask) as nested lists; padding positions have mask 0,
    so the last real prompt token of every row is adjacent to its first generated token.
    Raises: ValueError for an empty batch or an empty row.
    """
    if not sequences or any(not row for row in sequences):
        raise ValueError("batched generation needs nonempty prompt rows")
    width = max(len(row) for row in sequences)
    ids = [[pad_token_id] * (width - len(row)) + list(row) for row in sequences]
    mask = [[0] * (width - len(row)) + [1] * len(row) for row in sequences]
    return ids, mask


def trim_at_eos(tokens: list[int], eos_ids) -> tuple[list[int], bool]:
    """Cut one generated row after its first EOS; return (completion, truncated).

    Batched generation appends pad tokens after a finished row. Everything up to and
    including the first EOS is the row's own completion; a row without EOS reached the
    token cap and is truncated (an empty row is also truncated). Pad tokens before the
    first EOS are model output and are kept.
    """
    stops = set(eos_ids if isinstance(eos_ids, (list, tuple, set)) else [eos_ids])
    for index, token in enumerate(tokens):
        if int(token) in stops:
            return list(tokens[:index + 1]), False
    return list(tokens), True
