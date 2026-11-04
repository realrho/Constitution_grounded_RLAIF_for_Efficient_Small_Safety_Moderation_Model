"""Assemble one private transfer folder from verified archives and operator tools."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from package_handoff import verify_archive


def copy_verified(source: Path, target: Path) -> dict:
    """Copy a file without overwriting, hashing source stream and destination readback.

    Returns: Byte count and SHA-256. Raises OSError/ValueError on a failed copy.
    Partial targets remain evidence; rerun into a new bundle directory.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    with source.open("rb") as original, target.open("xb") as output:
        for chunk in iter(lambda: original.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
            output.write(chunk)
    with target.open("rb") as output:
        if hashlib.file_digest(output, "sha256").hexdigest() != digest.hexdigest():
            raise ValueError("copied archive hash differs from source")
    return {"bytes": target.stat().st_size, "sha256": digest.hexdigest()}


def build(out: Path, source: Path, models: Path, dependencies: Path, baselines: Path | None) -> dict:
    """Collect a new transfer set and explicitly disclose absent models/system prerequisites.

    Source must be a complete-bank handoff at current HEAD. No credentials, venvs
    or whole output directories are gathered. Heavy assets remain outside Git.
    """
    if out.exists():
        raise ValueError("choose a new transfer directory; preserve earlier sets")
    handoff = verify_archive(source)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if handoff["source_commit"] != head or handoff["rrd_state"] != "complete_real_bank":
        raise ValueError("source ZIP must contain the current committed source and complete bank")
    out.mkdir(parents=True)
    coverage = {"models": [], "missing_models": ["approved B1 snapshots"], "complete_for_all_baselines": False}
    inputs = {"source": source, "models": models, "dependencies": dependencies}
    if baselines:
        inputs["baselines"] = baselines
        with tarfile.open(baselines) as archive:
            coverage = json.load(archive.extractfile("export-manifest.json"))
            coverage.pop("files", None)
        required = [json.loads((ROOT / name).read_text()) for name in
                    json.loads((ROOT / "configs/protocol.json").read_text())["public_guard_profiles"]]
        expected = {(profile["model"], profile["revision"]) for profile in required}
        observed = {(entry["model"], entry["revision"]) for entry in coverage["models"]}
        if observed != expected or coverage["missing_models"] or not coverage["complete_for_all_baselines"]:
            raise ValueError("baseline archive does not match the current approved scope")
    files, archives = {}, {}
    for role, path in inputs.items():
        print(f"Copying and checking {role}: {path.name}", flush=True)
        files[path.name] = copy_verified(path, out / path.name)
        archives[role] = path.name
    for name in ["setup.sh", "bootstrap.py"]:
        files[name] = copy_verified(ROOT / "scripts/offline" / name, out / name)
    files["verify_transfer.py"] = copy_verified(ROOT / "scripts/verify_transfer.py", out / "verify_transfer.py")
    guide = (ROOT / "docs/h100_experiment_guide_ko.html").read_text(encoding="utf-8")
    # Standalone copy has no broken repository-relative links before source restoration.
    guide = re.sub(r'<a href="(?!#|https?://)([^"]+)">(.*?)</a>',
                   lambda match: f'<span title="Repository: {match[1]}">{match[2]} (repository)</span>', guide, flags=re.S)
    (out / "START_HERE.html").write_text(guide, encoding="utf-8")
    data = (out / "START_HERE.html").read_bytes()
    files["START_HERE.html"] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    manifest = {"schema_version": "offline-transfer-set-v1", "source_commit": head, "files": files,
                "archives": archives, "baseline_coverage": coverage,
                "core_training_assets_present": True,
                "all_comparison_models_present": coverage["complete_for_all_baselines"],
                "destination_gpu_verified": False,
                "system_prerequisites_not_bundled": ["Linux x86_64", "matching NVIDIA driver and running-kernel headers",
                    "Python 3.11 with venv/ensurepip", "Git, Bash, gcc, g++, make; tmux recommended"],
                "instruction": "Private transfer only. Open START_HERE.html. Verify SHA256SUMS through the trusted transfer channel."}
    (out / "bundle.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (out / "README.txt").write_text(
        "Open START_HERE.html. On Linux: bash setup.sh /absolute/new/work-directory\n"
        "Core Teacher/Student assets are included; see bundle.json for missing baselines.\n"
        "OS/kernel-specific drivers and Python are administrator prerequisites, not portable model dependencies.\n"
        "No experiments run during setup. Raw evidence and models are private; do not upload this folder to GitHub.\n")
    for name in ["bundle.json", "README.txt"]:
        files[name] = {"bytes": (out / name).stat().st_size,
                       "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()}
    (out / "SHA256SUMS").write_text("".join(f"{record['sha256']}  {name}\n" for name, record in files.items()))
    return {"directory": str(out.resolve()), "files": len(files) + 1,
            "bytes": sum(record["bytes"] for record in files.values()),
            "all_comparison_models_present": manifest["all_comparison_models_present"],
            "missing_models": coverage["missing_models"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["out", "source", "models", "dependencies"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--baselines", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.out, args.source, args.models, args.dependencies, args.baselines), indent=2))
