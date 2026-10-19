"""Inspect external settings without downloading weights or contacting servers."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
import re
import tomllib
from pathlib import Path

from policy_rlaif.models.service import ServiceConfig
from policy_rlaif.models.student.qwen import ModelConfig
from policy_rlaif.constitution.validation import validate_bundle

ROOT = Path(__file__).resolve().parents[1]


def inspect_settings(root: Path, stage: str, *, purpose: str = "smoke", environment_path: Path | None = None,
                     service_paths: dict[str, Path] | None = None) -> dict:
    """Return missing settings and local facts for construction, sft, or rl.

    Args: root: repository directory; stage: desired execution stage;
        purpose: smoke checks operational prerequisites; campaign also requires a frozen protocol.
    Returns: JSON-compatible report. IO/config errors become actionable issues.
    """
    issues = []
    environment = json.loads((environment_path or root / "configs/environment.json").read_text(encoding="utf-8"))
    required = ["ssh_host", "ssh_user", "remote_repository", "python_executable", "gpu_type", "gpu_count", "policy_review"]
    required += ["rubric_queries", "other_split_queries"] if stage == "construction" else ["train_queries"]
    for key in required:
        value = environment.get(key)
        if value is None or str(value).strip() in {"", "TBU"}:
            issues.append(f"configs/environment.json:{key} = TBU")
    paths = ["policy_review"]
    paths += ["rubric_queries", "other_split_queries"] if stage == "construction" else ["train_queries"]
    for key in paths:
        value = environment.get(key)
        if value and value != "TBU" and not (root / value).is_file():
            issues.append(f"configs/environment.json:{key}: file does not exist: {value}")
    profiles = (["teacher_service", "student_service"] if stage == "construction"
                else ["student" if stage == "sft" else "student_b2"])
    for name in profiles:
        path = (service_paths or {}).get(name, root / "configs/models" / f"{name}.json")
        try:
            schema = ServiceConfig if name.endswith("_service") else ModelConfig
            profile = schema.model_validate_json(path.read_text(encoding="utf-8"))
            profile.validate_ready()
            if name == "teacher_service":
                profile.teacher_identity()
        except (ValueError, OSError) as error:
            issues.append(f"{path}: {error}")
    protocol = {}
    try:
        protocol = json.loads((root / "configs/protocol.json").read_text(encoding="utf-8"))
        constitution_manifest = (root / protocol["constitution_manifest"]).resolve()
        if not constitution_manifest.is_relative_to(root.resolve()):
            raise ValueError("constitution manifest must stay inside the repository")
        validate_bundle(constitution_manifest.parent, require_approved=True)
    except (ValueError, OSError) as error:
        issues.append(f"policy bundle: {error}")
    try:
        if purpose == "campaign":
            # The eventual checkpoint is selected during development, after training.
            design = {key: value for key, value in protocol.items() if key != "development_selection"}
            if protocol.get("status") != "frozen" or unresolved(design):
                issues.append("Main experiment protocol is not frozen: " + ", ".join(unresolved(design)))
    except (ValueError, OSError) as error:
        issues.append(f"research governance: {error}")
    pins = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]["train"]
    expected = dict(re.findall(r"^([\w-]+)==([\w.]+)$", "\n".join(pins), flags=re.MULTILINE))
    packages = {}
    for name in ("pydantic", "numpy", "torch", "transformers", "peft", "accelerate", "bitsandbytes"):
        try:
            packages[name] = importlib.metadata.version(name)
            if stage != "construction" and name in expected and packages[name].split("+")[0] != expected[name]:
                issues.append(f"training dependency mismatch: {name}=={expected[name]} required, found {packages[name]}")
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
    return {"stage": stage, "purpose": purpose, "python": platform.python_version(), "packages": packages,
            "cuda_available": cuda, "issues": issues, "configuration_ready": not issues,
            "server_contacted": False, "training_validated": False,
            "teacher_validation": "development evidence only; no approval gate",
            "gold_required_for": "quality scoring and Student model selection, not unlabeled GPU smoke inference"}


def unresolved(value, prefix: str = "") -> list[str]:
    """Return paths to unset governance values; never interpret a placeholder as approval."""
    if isinstance(value, dict):
        return [path for key, item in value.items() for path in unresolved(item, f"{prefix}.{key}".strip("."))]
    if isinstance(value, list):
        return [path for index, item in enumerate(value) for path in unresolved(item, f"{prefix}[{index}]")]
    return [prefix] if value is None or isinstance(value, str) and value.strip() in {"", "TBU", "TBD"} else []


def main() -> None:
    """Print a report; --require-ready exits nonzero for unresolved settings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("construction", "sft", "rl"), default="construction")
    parser.add_argument("--require-ready", action="store_true")
    parser.add_argument("--purpose", choices=("smoke", "campaign"), default="smoke")
    parser.add_argument("--environment", type=Path)
    parser.add_argument("--teacher-service", type=Path)
    parser.add_argument("--student-service", type=Path)
    args = parser.parse_args()
    report = inspect_settings(ROOT, args.stage, purpose=args.purpose, environment_path=args.environment,
        service_paths={key: value for key, value in {"teacher_service": args.teacher_service,
                       "student_service": args.student_service}.items() if value is not None})
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.require_ready and report["issues"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
