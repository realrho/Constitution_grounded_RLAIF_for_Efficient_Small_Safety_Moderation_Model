"""Install a verified transfer set on Linux without package indexes or privilege changes.

Only standard-library imports are used until the pinned client environment exists.
Driver/kernel/Python installation belongs to the host administrator, not this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify_transfer import _portable_name, verify_transfer


def file_hash(path: Path) -> str:
    """Return a streaming SHA-256; raise OSError for an unreadable file."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify_bundle(bundle: Path) -> dict:
    """Check listed transfer bytes and safe paths before executing bundled source.

    Returns: Parsed bundle metadata. Raises ValueError on missing or changed files.
    Authenticity requires comparing SHA256SUMS through the team's transfer channel.
    """
    manifest = json.loads((bundle / "bundle.json").read_text())
    for name, record in manifest["files"].items():
        if not _portable_name(name):
            raise ValueError("unsafe transfer path")
        path = bundle / name
        if path.is_symlink() or path.stat().st_size != record["bytes"] or file_hash(path) != record["sha256"]:
            raise ValueError(f"transfer file missing or changed: {name}")
    return manifest


def extract_source(archive: Path, destination: Path) -> dict:
    """Verify source ZIP members and payload hashes, then extract to a new directory.

    Rejects traversal, aliases, symlinks and additional members. Returns handoff.json.
    Raises ValueError on any integrity failure; existing destinations are untouched.
    """
    if destination.exists():
        raise ValueError("source extraction destination must be new")
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        names = [entry.filename for entry in entries]
        if (len(set(x.casefold() for x in names)) != len(names)
                or any(not _portable_name(x) for x in names)
                or any((entry.external_attr >> 16) & 0o170000 == 0o120000 for entry in entries)):
            raise ValueError("unsafe or duplicate source ZIP member")
        manifest = json.loads(source.read("handoff.json"))
        if set(names) != set(manifest["files_sha256"]) | {"handoff.json"}:
            raise ValueError("source archive membership mismatch")
        for name, expected in manifest["files_sha256"].items():
            with source.open(name) as handle:
                if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                    raise ValueError(f"source payload changed: {name}")
        destination.mkdir(parents=True)
        for name in names:
            target = destination.joinpath(*PurePosixPath(name).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open(name) as handle, target.open("xb") as output:
                shutil.copyfileobj(handle, output, 4 * 1024 * 1024)
    return manifest


def host_report() -> dict:
    """Inspect OS, tools and one H100; never installs packages or changes the driver."""
    required = ["git", "gcc", "g++", "make", "nvidia-smi", "bash"]
    missing = [name for name in required if shutil.which(name) is None]
    result = {"platform": platform.platform(), "python": platform.python_version(), "missing_tools": missing}
    if platform.system() != "Linux" or platform.machine() not in {"x86_64", "AMD64"} or sys.version_info[:2] != (3, 11):
        raise ValueError("requires Linux x86_64 and Python 3.11; see START_HERE.html")
    if missing:
        raise ValueError(f"missing system prerequisites: {', '.join(missing)}; see START_HERE.html")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"], text=True)
    rows = [line.split(",") for line in gpu.strip().splitlines()]
    if len(rows) != 1 or "H100" not in rows[0][0] or int(rows[0][1]) < 80000:
        raise ValueError("requires one visible H100 80GB; do not substitute hardware silently")
    result["gpu"] = gpu.strip()
    return result


def install(bundle: Path, work: Path) -> None:
    """Verify assets, clone source and install isolated client/serving environments.

    Uses a new workspace and logs every subprocess. Partial failures are preserved;
    use a fresh workspace after diagnosis instead of overwriting a partial install.
    No model inference runs. A successful installation is not GPU acceptance.
    """
    if work.exists():
        raise ValueError("work directory already exists; preserve it and choose a new directory")
    host = host_report()
    manifest = verify_bundle(bundle)
    payload_bytes = sum(manifest["files"][name]["bytes"] for name in manifest["archives"].values())
    parent = work.parent
    if not parent.is_dir():
        raise ValueError("create the intended workspace parent before setup")
    if shutil.disk_usage(parent).free < payload_bytes + 40 * 1024**3:
        raise ValueError("insufficient setup space for unpacked assets and two environments; campaign storage is additional")
    work.mkdir()
    (work / "host.json").write_text(json.dumps(host, indent=2))
    env = os.environ.copy()
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    def run(*command: str, cwd: Path = work) -> None:
        """Execute one local command with captured combined logs; propagate failure."""
        with (work / "setup.log").open("a") as log:
            log.write("\nCOMMAND " + json.dumps([str(x) for x in command]) + "\n")
            log.flush()
            subprocess.run([str(x) for x in command], cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)

    source_name = manifest["archives"]["source"]
    source = extract_source(bundle / source_name, work / "package")
    repo = work / "repository"
    run("git", "clone", "--branch", source["source_branch"], work / "package/repository.bundle", repo)
    observed = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if observed != source["source_commit"]:
        raise ValueError("restored source commit mismatch")
    for role in ["models", "dependencies", "baselines"]:
        if role in manifest["archives"]:
            name = manifest["archives"][role]
            verify_transfer(bundle / name, manifest["files"][name]["sha256"], work / role)
    evidence = work / "package/evidence/development-results-v8-20261104-r2-recovered-r3.tgz"
    verify_transfer(evidence, source["files_sha256"]["evidence/" + evidence.name], work / "evidence")
    # Baseline snapshots are kept separate, then exposed under the same immutable HF cache.
    if (work / "baselines/hub").exists():
        for path in (work / "baselines/hub").iterdir():
            target = work / "models/hub" / path.name
            if target.exists():
                raise ValueError("baseline cache collides with a core model")
            target.symlink_to(path, target_is_directory=True)
    wheelhouse = work / "dependencies/offline-dependencies-v2"
    for folder, role in [(".venv", "client"), (".venv-serving", "serving")]:
        venv = repo / folder
        run(sys.executable, "-m", "venv", venv)
        python = venv / "bin/python"
        run(python, "-m", "pip", "install", "--no-index", "--find-links", wheelhouse / role / "wheels",
            "-r", wheelhouse / role / "requirements.txt")
        if role == "client":
            run(python, "-m", "pip", "install", "--no-index", "--no-deps", "--find-links",
                wheelhouse / "build-tools", "-e", repo)
        run(python, "-m", "pip", "check")
    state = {"source_commit": observed, "bundle_sha256": file_hash(bundle / "bundle.json"),
             "hf_home": str(work / "models"), "serving_venv": str(repo / ".venv-serving"),
             "smoke_references": str(work / "evidence/repository/data/references/development-v8-20261104-r2/references.jsonl"),
             "smoke_references_sha256": file_hash(work / "evidence/repository/data/references/development-v8-20261104-r2/references.jsonl"),
             "baseline_coverage": manifest["baseline_coverage"], "gpu_acceptance_complete": False}
    (repo / "outputs").mkdir(exist_ok=True)
    (repo / "outputs/experiment-installation.json").write_text(json.dumps(state, indent=2) + "\n")
    print(f"Installed. Next: cd {repo}\n.venv/bin/python scripts/gpu/run_experiment.py acceptance --run-id first --execute")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    try:
        install(args.bundle.resolve(), args.work.resolve())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"Setup stopped: {error}\nExisting outputs are preserved; see setup.log and START_HERE.html.\n")
