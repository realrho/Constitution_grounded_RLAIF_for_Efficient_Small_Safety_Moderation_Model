"""Report real environment facts without downloading or allocating model weights."""
import importlib.metadata
import json
import platform
import shutil
import subprocess


def main() -> None:
    """Print Python/library/CUDA facts; unavailable fields remain explicit and never imply GPU readiness."""
    result = {"python": platform.python_version(), "platform": platform.platform(), "packages": {}}
    for name in ("pydantic", "torch", "transformers", "trl", "datasets", "peft", "accelerate"):
        try:
            result["packages"][name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result["packages"][name] = None
    if shutil.which("nvidia-smi"):
        process = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv"],
                                 capture_output=True, text=True, timeout=20)
        result["nvidia_smi"] = process.stdout.strip() or process.stderr.strip()
    else:
        result["nvidia_smi"] = "unavailable"
    result["training_validated"] = False
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
