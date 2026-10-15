"""Content-verified checkpoints, published only after model and optimizer saves finish."""
from pathlib import Path

from ..io import append_jsonl, read_json, read_jsonl, write_json
from ..pipeline import file_hash


def artifact_hashes(directory: Path) -> dict[str, str]:
    """Hash all regular files below directory, excluding the checkpoint manifest itself.

    Args: directory: Existing artifact directory.
    Returns: Relative POSIX paths mapped to SHA-256 values.
    Raises: ValueError for missing/empty directories or symlinks; OSError on read failure.
    """
    if not directory.is_dir():
        raise ValueError(f"artifact directory is missing: {directory}")
    files = sorted(directory.rglob("*"))
    if any(path.is_symlink() for path in files):
        raise ValueError("artifact directories cannot contain symlinks")
    hashes = {path.relative_to(directory).as_posix(): file_hash(path) for path in files
              if path.is_file() and path.name != "checkpoint_manifest.json"}
    if not hashes:
        raise ValueError("artifact directory is empty")
    return hashes


def verify_checkpoint(directory: Path, lock_hash: str | None = None) -> dict:
    """Verify all checkpoint bytes and optionally their training-lock identity.

    Returns: The completed checkpoint manifest. Raises: ValueError for changed files,
        mismatched runs, or incomplete state; OSError for missing artifacts.
    """
    manifest = read_json(directory / "checkpoint_manifest.json")
    if (manifest.get("status") != "complete" or type(manifest.get("step")) is not int
            or manifest["step"] < 1
            or not {"optimizer_rng.pt", "update_metrics.json"} <= manifest.get("files_sha256", {}).keys()):
        raise ValueError("incomplete checkpoint manifest")
    if lock_hash is not None and manifest.get("lock_hash") != lock_hash:
        raise ValueError("checkpoint belongs to a different training lock")
    if artifact_hashes(directory) != manifest["files_sha256"]:
        raise ValueError("checkpoint artifact hash mismatch")
    return manifest


def reconcile_metrics(output: Path, checkpoint: Path) -> None:
    """Recover the last committed metric after a checkpoint-to-ledger interruption.

    Args: output: Run directory; checkpoint: Latest already-verified checkpoint.
    Returns: None; appends at most one hash-protected record.
    Raises: ValueError for missing earlier steps, conflicting records or malformed JSON.
        Partial lines are rejected rather than silently dropping accounting evidence.
    """
    recorded = read_json(checkpoint / "update_metrics.json")
    manifest = read_json(checkpoint / "checkpoint_manifest.json")
    if recorded["step"] != manifest["step"]:
        raise ValueError("checkpoint metric and state steps disagree")
    path = output / "training_metrics.jsonl"
    rows = read_jsonl(path) if path.exists() else []
    steps = [row["step"] for row in rows]
    expected = list(range(1, recorded["step"] + 1))
    if steps == expected[:-1]:
        append_jsonl(path, recorded)
    elif steps != expected or rows[-1] != recorded:
        raise ValueError("training metrics conflict with the completed checkpoint")


def publish_checkpoint(model, tokenizer, optimizer, randomizer, output: Path,
                       step: int, lock_hash: str, metrics: dict, step_started: float) -> Path:
    """Save model, optimizer and RNG into staging, then atomically publish a checkpoint.

    Args: model/tokenizer: HF save interfaces; optimizer: torch optimizer; randomizer:
        sampling RNG; output: Run directory; step: Completed update; lock_hash: Run identity;
        metrics: Update measurements; step_started: perf_counter at update start.
    Returns: Published checkpoint directory. Raises: IO/runtime errors without publishing
        incomplete state. An interrupted staging directory is retained as failure evidence.
    """
    from uuid import uuid4
    import time
    import torch

    checkpoint_started = time.perf_counter()
    destination = output / f"checkpoint-{step}"
    if destination.exists():
        raise ValueError("checkpoint already exists; refusing to overwrite evidence")
    staging = output / f".checkpoint-{step}-{uuid4().hex}.pending"
    staging.mkdir()
    model.save_pretrained(staging)
    tokenizer.save_pretrained(staging)
    torch.save({"optimizer": optimizer.state_dict(), "torch_rng": torch.get_rng_state(),
                "cuda_rng": torch.cuda.get_rng_state_all(), "python_rng": randomizer.getstate(),
                "step": step, "lock_hash": lock_hash}, staging / "optimizer_rng.pt")
    hashes = artifact_hashes(staging)
    # Commit metrics with the state, closing the crash window before JSONL append.
    measured_at = time.perf_counter()
    write_json(staging / "update_metrics.json", {**metrics, "step": step,
               "step_wall_seconds": measured_at - step_started,
               "checkpoint_write_seconds": measured_at - checkpoint_started})
    hashes["update_metrics.json"] = file_hash(staging / "update_metrics.json")
    write_json(staging / "checkpoint_manifest.json", {"status": "complete", "step": step,
               "lock_hash": lock_hash, "files_sha256": hashes})
    staging.rename(destination)
    return destination
