"""Download pinned comparison snapshots and export a manifest-bound offline TAR.

Run on a connected staging computer, never during an offline experiment. Public
downloads ignore stored credentials. --authenticated reads only HF_TOKEN from the
process environment; it never accepts, logs or packages a token value.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]


def fetch(staging: Path, output: Path, authenticated: bool = False) -> dict:
    """Fetch exact revisions, verify upstream hashes and export available models.

    Args: staging: Resumable private download directory; output: New TAR filename;
        authenticated: Whether to use the explicitly supplied HF_TOKEN environment.
    Returns: A coverage report; inaccessible models remain listed as missing.
    Raises: ValueError for a changed upstream identity or an existing output.
        Download failures are recorded per model without promoting partial snapshots.
    """
    from huggingface_hub import snapshot_download

    if output.exists():
        raise ValueError("choose a new archive; existing releases are never overwritten")
    token = os.environ.get("HF_TOKEN") if authenticated else False
    if authenticated and not token:
        raise ValueError("--authenticated requires HF_TOKEN in the process environment")
    report = {"models": [], "missing_models": [], "files": []}
    for configured_path in json.loads((ROOT / "configs/protocol.json").read_text())["public_guard_profiles"]:
        profile = json.loads((ROOT / configured_path).read_text())
        name = Path(configured_path).stem
        model, revision = profile["model"], profile["revision"]
        entry = {"profile": name, "model": model, "revision": revision}
        try:
            # Listing metadata is public even for gated models; never put a token in a URL.
            with urlopen(f"https://huggingface.co/api/models/{model}/revision/{revision}?blobs=true", timeout=60) as response:
                metadata = json.load(response)
            if metadata["sha"] != revision:
                raise ValueError("upstream revision differs from the pinned identity")
            relative = f"hub/models--{model.replace('/', '--')}/snapshots/{revision}"
            target = staging / relative
            snapshot_download(model, revision=revision, local_dir=target, token=token, max_workers=4)
            files = []
            for remote in metadata["siblings"]:
                path = target / remote["rfilename"]
                size = path.stat().st_size
                with path.open("rb") as handle:
                    sha256 = hashlib.file_digest(handle, "sha256").hexdigest()
                if "lfs" in remote:
                    agrees = sha256 == remote["lfs"]["sha256"]
                else:
                    blob = hashlib.sha1(f"blob {size}\0".encode())
                    with path.open("rb") as handle:
                        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
                            blob.update(chunk)
                    agrees = blob.hexdigest() == remote["blobId"]
                if size != remote["size"] or not agrees:
                    raise ValueError("downloaded snapshot differs from upstream identity")
                files.append({"path": f"{relative}/{remote['rfilename']}", "size": size, "sha256": sha256})
            report["files"].extend(files)
            report["models"].append({**entry, "files": len(files), "upstream_verified": True})
        except Exception as error:
            # Exception text can include signed redirect URLs; record only the type/status.
            status = getattr(getattr(error, "response", None), "status_code", None)
            report["missing_models"].append({**entry, "error_type": type(error).__name__, "http_status": status})
        staging.mkdir(parents=True, exist_ok=True)
        (staging / "coverage.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({"model": model, "available": any(x["model"] == model for x in report["models"])}), flush=True)
    report["complete_for_all_baselines"] = not report["missing_models"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(output, "x") as archive:
        for record in report["files"]:
            archive.add(staging / record["path"], arcname=record["path"], recursive=False)
        manifest = staging / "export-manifest.json"
        manifest.write_text(json.dumps(report, indent=2) + "\n")
        archive.add(manifest, arcname="export-manifest.json", recursive=False)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staging", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--authenticated", action="store_true")
    args = parser.parse_args()
    result = fetch(args.staging, args.out, args.authenticated)
    print(json.dumps({key: value for key, value in result.items() if key != "files"}, indent=2))
    raise SystemExit(0 if result["complete_for_all_baselines"] else 2)
