"""Install pinned environments and download models on a connected Linux H100.

No archives, cloud account or private preparation outputs are required. System
drivers are never changed; inference/training remain explicit later commands.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from verify_transfer import _portable_name
from source_archive import INVENTORY, archive_identity, archive_inventory, installed_inventory, verify_members


def sha(path: Path) -> str:
    """Return streaming SHA-256 for a readable file; propagate filesystem errors."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read(path: Path) -> dict:
    """Read UTF-8 JSON metadata, raising for malformed or absent files."""
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: dict) -> None:
    """Atomically publish setup evidence without exposing a partial JSON document."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".building")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def model_profiles(root: Path = ROOT) -> list[dict]:
    """Return the fixed Teacher/Student and approved B1 profiles from tracked config."""
    protocol = read(root / "configs/protocol.json")
    paths = ["configs/models/teacher.json", "configs/models/student.json", *protocol["public_guard_profiles"]]
    profiles = [read(root / path) for path in paths]
    candidates = next(arm["candidates"] for arm in read(root / "configs/experiments/registry.json")["arms"] if arm["id"] == "B1")
    if candidates != [profile["model"] for profile in profiles[2:]]:
        raise ValueError("B1 registry and protocol disagree")
    return profiles


def host_report() -> dict:
    """Check Linux/Python/tools/H100 without changing the operating system.

    Returns measured host facts. Raises ValueError before downloads if prerequisites
    are absent; nvidia-smi errors propagate. See the HTML for driver installation.
    """
    if platform.system() != "Linux" or platform.machine() != "x86_64" or sys.version_info[:2] != (3, 11):
        raise ValueError("requires Linux x86_64 and Python 3.11")
    missing = [tool for tool in ["git", "gcc", "g++", "make", "bash", "nvidia-smi"] if not shutil.which(tool)]
    if missing:
        raise ValueError(f"missing system tools: {', '.join(missing)}; see the HTML setup section")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"], text=True).strip()
    rows = [row.split(",") for row in gpu.splitlines()]
    if len(rows) != 1 or "H100" not in rows[0][0] or int(rows[0][1]) < 80000:
        raise ValueError("this frozen setup requires one H100 80GB")
    return {"platform": platform.platform(), "python": platform.python_version(), "gpu": gpu}


def verify_snapshot(snapshot: Path, metadata: dict, revision: str) -> list[dict]:
    """Verify every downloaded file against upstream Git/LFS identity at one revision.

    Returns compact size/hash records, never model content. Raises ValueError on
    changed revision, unsafe member names, missing bytes or hash mismatch.
    """
    if metadata["sha"] != revision:
        raise ValueError("download metadata differs from pinned revision")
    records = []
    for remote in metadata["siblings"]:
        name = remote["rfilename"]
        if not _portable_name(name):
            raise ValueError("unsafe model filename")
        path = snapshot / name
        size, checksum = path.stat().st_size, sha(path)
        if "lfs" in remote:
            matches = checksum == remote["lfs"]["sha256"]
        else:
            # Small metadata files use the Git blob identity, not the LFS SHA-256.
            digest = hashlib.sha1(f"blob {size}\0".encode())
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
                    digest.update(chunk)
            matches = digest.hexdigest() == remote["blobId"]
        if size != remote["size"] or not matches:
            raise ValueError(f"model file differs from upstream: {name}")
        records.append({"path": name, "bytes": size, "sha256": checksum})
    return records


def download_models(cache: Path, out: Path) -> None:
    """Download exact snapshots into the server cache, with no duplicate TAR creation.

    Existing cache bytes are reusable. HF_TOKEN is read only from the environment
    if explicitly supplied. No token is placed in arguments, reports or archives.
    Download errors propagate without substituting a model or revision.
    """
    from huggingface_hub import snapshot_download
    models = []
    for profile in model_profiles():
        model, revision = profile["model"], profile["revision"]
        print(f"Downloading/checking {model} at {revision}", flush=True)
        with urlopen(f"https://huggingface.co/api/models/{model}/revision/{revision}?blobs=true", timeout=60) as response:
            metadata = json.load(response)
        snapshot = Path(snapshot_download(model, revision=revision, cache_dir=str(cache / "hub"),
                                         token=os.environ.get("HF_TOKEN") or False, max_workers=4))
        models.append({"model": model, "revision": revision, "snapshot": str(snapshot),
                       "files": verify_snapshot(snapshot, metadata, revision)})
        write(out, {"status": "downloading", "models": models})
    write(out, {"status": "complete", "models": models})


def verify_environment(requirements: Path, out: Path, serving: bool) -> None:
    """Check every pinned installed version plus actual CUDA and serving imports.

    Runs inside the environment under inspection. Raises on drift, missing packages
    or unavailable CUDA; records versions without loading pretrained model weights.
    """
    versions = {}
    for line in requirements.read_text().splitlines():
        if " @ " in line:
            name, expected = "en-core-web-sm", "3.8.0"
        else:
            name, expected = line.split("==", 1)
        actual = importlib.metadata.version(name)
        if actual != expected:
            raise ValueError(f"dependency mismatch: {name}; expected {expected}, found {actual}")
        versions[name] = actual
    import torch
    if not torch.cuda.is_available() or torch.version.cuda != "12.8" or not torch.cuda.is_bf16_supported():
        raise ValueError("CUDA 12.8/bf16 unavailable in the installed environment")
    if serving:
        import vllm
        if vllm.__version__ != "0.18.1":
            raise ValueError("serving version mismatch")
    write(out, {"versions": versions, "cuda": torch.version.cuda, "device": torch.cuda.get_device_name(0),
                "pretrained_inference_executed": False})


def checkout_commit(root: Path) -> str:
    """Return the clean checkout's HEAD, or raise ValueError if setup cannot verify lineage.

    root must be the project checkout itself. An extracted ZIP can sit inside
    another repository, and even a locally initialized ZIP can have a valid HEAD.
    The corpus manifest names the historical commit the later row audit reads.
    """
    if not (root / ".git").exists():
        raise ValueError("for an extracted GitHub ZIP, pass --source-zip /path/to/original.zip")
    if not shutil.which("git"):
        raise ValueError("install Git before running setup")
    if subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"], cwd=root, text=True).strip() == "true":
        raise ValueError("full Git history is required; run git fetch --unshallow or clone main without --depth")
    parent = read(root / "data/corpus/english_search_v2/summary.json")["parent_commit"]
    if subprocess.run(["git", "cat-file", "-e", f"{parent}^{{commit}}"], cwd=root, stderr=subprocess.DEVNULL).returncode:
        raise ValueError("missing the corpus parent commit; make a fresh full clone of main from GitHub")
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip():
        raise ValueError("start from a clean Git checkout")
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def setup(cache: Path, references: Path | None, resume: bool, source_zip: Path | None = None) -> None:
    """Install two environments and four pinned models, preserving partial setup logs.

    Args: cache: Server-local HF_HOME; references: Optional existing 32-row smoke
        JSONL; resume: Continue only an identical setup lock after interruption;
        source_zip: Original owner-supplied GitHub Download ZIP for archive installations.
    Raises: ValueError/CalledProcessError on incompatibility; never deletes an
        existing environment or silently changes scientific configuration.
    """
    record = ROOT / "outputs/experiment-setup"
    state = record / "setup_lock.json"
    previous = read(state) if state.exists() else {}
    inventory = None
    if source_zip is not None:
        inventory = archive_inventory(source_zip)
    elif resume and "source_archive_sha256" in previous:
        inventory = installed_inventory(ROOT, previous)
    if inventory is not None:
        verify_members(ROOT, inventory)
        identity = archive_identity(inventory)
    else:
        identity = {"source_commit": checkout_commit(ROOT)}
    host = host_report()
    lock = {**identity, "hf_home": str(cache), "requirements_sha256": {
        role: sha(ROOT / f"configs/dependencies/{role}.txt") for role in ["client", "serving"]},
        "smoke_references": str(references) if references else None,
        "smoke_references_sha256": sha(references) if references else None}
    if state.exists():
        if previous != lock or not resume:
            raise ValueError("setup exists; use --resume with identical source, cache and reference arguments")
    elif any((ROOT / name).exists() for name in [".venv", ".venv-serving"]):
        raise ValueError("unmanaged environment exists; use a fresh checkout, not an overwrite")
    cache.mkdir(parents=True, exist_ok=True)
    host["cache_free_bytes"] = shutil.disk_usage(cache).free
    if inventory is not None:
        write(ROOT / INVENTORY, inventory)
    write(state, lock)
    attempt = record / str(time.time_ns())
    write(attempt / "host.json", host)
    env = os.environ.copy()
    for name in ["HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "PIP_NO_INDEX", "PYTHONPATH", "PYTHONHOME",
                 "PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PIP_FIND_LINKS"]:
        env.pop(name, None)
    env.update(HF_HOME=str(cache), PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_CONFIG_FILE=os.devnull,
               HF_HUB_DISABLE_IMPLICIT_TOKEN="1")

    def run(*command) -> None:
        """Run one installation/check command with a durable combined log; propagate failure."""
        print(f"Setup step: {command[0]}; log: {attempt / 'setup.log'}", flush=True)
        with (attempt / "setup.log").open("a") as log:
            log.write(json.dumps([str(arg) for arg in command]) + "\n")
            log.flush()
            subprocess.run([str(arg) for arg in command], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)

    for role, directory in [("client", ".venv"), ("serving", ".venv-serving")]:
        venv = ROOT / directory
        if not (venv / "bin/python").exists():
            run(sys.executable, "-m", "venv", venv)
        python = venv / "bin/python"
        requirements = ROOT / f"configs/dependencies/{role}.txt"
        run(python, "-m", "pip", "install", "--index-url", "https://pypi.org/simple", "--only-binary=:all:",
            "--report", attempt / f"{role}-install.json", "-r", requirements)
        if role == "client":
            # Build tools stay isolated from the recorded runtime setuptools version.
            run(python, "-m", "pip", "download", "--index-url", "https://pypi.org/simple", "--no-deps",
                "--dest", record / "build-tools", "setuptools==80.9.0", "wheel==0.45.1")
            run(python, "-m", "pip", "install", "--no-index", "--no-deps", "--find-links", record / "build-tools", "-e", ROOT)
        run(python, "-m", "pip", "check")
        run(python, __file__, "--verify-environment", role, "--out", attempt / f"{role}-environment.json")
    client = ROOT / ".venv/bin/python"
    # Cheap configuration/lineage checks precede large weight downloads.
    for script, arguments in [("check_repository.py", []), ("validate_policy_bundle.py", ["--require-approved"]),
                              ("validate_query_corpus.py", ["--verify-release" if inventory is not None else "--verify-parent",
                                                            "--verify-families"])]:
        run(client, ROOT / "scripts" / script, *arguments)
    run(client, __file__, "--download-models", "--cache", cache, "--out", attempt / "models.json")
    models = read(attempt / "models.json")
    expected_models = [(profile["model"], profile["revision"]) for profile in model_profiles(ROOT)]
    if (models["status"] != "complete"
            or [(model["model"], model["revision"]) for model in models["models"]] != expected_models
            or any(not model["files"] for model in models["models"])):
        raise ValueError("model download incomplete")
    installation = {**lock, "mode": "connected_server", "serving_venv": str(ROOT / ".venv-serving"),
                    "model_manifest": str(attempt / "models.json"), "model_manifest_sha256": sha(attempt / "models.json"),
                    "setup_evidence": str(attempt), "gpu_acceptance_complete": False}
    write(ROOT / "outputs/experiment-installation.json", installation)
    print("Setup complete; no pretrained inference/training executed. Next:\n"
          ".venv/bin/python scripts/gpu/run_experiment.py acceptance --run-id first --execute")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".model-cache/huggingface")
    parser.add_argument("--smoke-references", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--source-zip", type=Path, help="Original GitHub Download ZIP to verify against the extracted files")
    internal = parser.add_mutually_exclusive_group()
    internal.add_argument("--download-models", action="store_true", help=argparse.SUPPRESS)
    internal.add_argument("--verify-environment", choices=["client", "serving"], help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        if args.download_models:
            download_models(args.cache.resolve(), args.out)
        elif args.verify_environment:
            verify_environment(ROOT / f"configs/dependencies/{args.verify_environment}.txt", args.out, args.verify_environment == "serving")
        else:
            setup(args.cache.resolve(), args.smoke_references.resolve() if args.smoke_references else None,
                  args.resume, args.source_zip)
    except Exception as error:
        # Download exception text may contain signed URLs. Logs retain local step evidence.
        message = str(error) if isinstance(error, ValueError) else type(error).__name__
        parser.exit(2, f"Setup stopped: {message}. See docs/h100_experiment_guide_ko.html#resume. "
                       "If setup created a log, preserve outputs/experiment-setup.\n")
