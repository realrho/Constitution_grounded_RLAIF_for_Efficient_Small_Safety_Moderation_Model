"""Inspect external settings without downloading weights or contacting servers."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
from pathlib import Path

from policy_rlaif.models.service import ServiceConfig
from policy_rlaif.models.student.qwen import ModelConfig
from policy_rlaif.constitution.validation import validate_bundle

ROOT = Path(__file__).resolve().parents[1]


def inspect_settings(root: Path, stage: str) -> dict:
    """Return missing settings and local facts for construction, sft, or rl.

    Args: root: repository directory; stage: desired execution stage.
    Returns: JSON-compatible report. IO/config errors become actionable issues.
    """
    issues = []
    environment = json.loads((root / "configs/environment.json").read_text(encoding="utf-8"))
    for key, value in environment.items():
        if value is None or str(value).strip() in {"", "TBU"}:
            issues.append(f"configs/environment.json:{key} = TBU")
    profiles = (["teacher_service", "student_service"] if stage == "construction"
                else ["student" if stage == "sft" else "student_b2"])
    for name in profiles:
        path = root / "configs/models" / f"{name}.json"
        try:
            schema = ServiceConfig if name.endswith("_service") else ModelConfig
            profile = schema.model_validate_json(path.read_text(encoding="utf-8"))
            profile.validate_ready()
        except (ValueError, OSError) as error:
            issues.append(f"{path.relative_to(root)}: {error}")
    try:
        protocol = json.loads((root / "configs/protocol.json").read_text(encoding="utf-8"))
        constitution_manifest = (root / protocol["constitution_manifest"]).resolve()
        if not constitution_manifest.is_relative_to(root.resolve()):
            raise ValueError("constitution manifest must stay inside the repository")
        validate_bundle(constitution_manifest.parent, require_approved=True)
    except (ValueError, OSError) as error:
        issues.append(f"policy bundle: {error}")
    packages = {}
    for name in ("pydantic", "numpy", "torch", "transformers", "peft", "accelerate", "bitsandbytes"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
            if stage != "construction" and name in {"torch", "transformers", "peft", "accelerate", "bitsandbytes"}:
                issues.append(f"missing training dependency: {name}")
    cuda = None
    if stage != "construction":
        try:
            import torch
            cuda = torch.cuda.is_available()
        except ImportError:
            cuda = False
        if not cuda:
            issues.append("CUDA unavailable here; run this stage on the external GPU host")
    return {"stage": stage, "python": platform.python_version(), "packages": packages,
            "cuda_available": cuda, "issues": issues, "configuration_ready": not issues,
            "server_contacted": False, "training_validated": False}


def main() -> None:
    """Print a report; --require-ready exits nonzero for unresolved settings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("construction", "sft", "rl"), default="construction")
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    report = inspect_settings(ROOT, args.stage)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.require_ready and report["issues"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
