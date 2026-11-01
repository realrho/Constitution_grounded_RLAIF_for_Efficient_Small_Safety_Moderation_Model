#!/usr/bin/env python3
"""Write ignored runtime copies of the tracked service profiles for one GPU run.

Only transport/scheduling fields may differ from ``configs/models/*_service.json``:
``base_url``, ``server_identity_path``, ``max_concurrency`` and ``timeout_seconds``.
Model, revision, precision, sampling, token limits and served context stay
byte-for-byte the tracked values; any other difference raises before writing.

Three copies are written because the preparation lock records the Teacher profile
used for ``rrd-prepare`` (it must stay identical between the teacher and student
stages), while ``rrd-build`` verifies a freshly restarted Teacher with a new
identity file and needs a longer per-request timeout for large construction calls.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from policy_rlaif.models.service import ServiceConfig

ROOT = Path(__file__).resolve().parents[2]
RUNTIME_ONLY = {"base_url", "server_identity_path", "max_concurrency", "timeout_seconds"}
CANDIDATE_DIR = "drafts/rrd-candidate-v8"
# Source files whose exact bytes a pilot run binds; the candidate approval record must
# exist before any stage can be locked, so an unapproved packet cannot be resumed into.
LOCK_SOURCES = (
    "src/policy_rlaif/models/teacher/__init__.py", "src/policy_rlaif/evidence.py",
    "configs/protocol.json", "configs/rrd/default.json", "configs/models/teacher_service.json",
    "configs/models/student_service.json", "constitution/community_guidelines/policy.json",
    "constitution/community_guidelines/taxonomy.json", f"{CANDIDATE_DIR}/approval.json",
    "scripts/diagnose_rrd_pilot.py", "scripts/build_rrd_pilot_inputs.py",
    f"{CANDIDATE_DIR}/candidate_manifest.json", f"{CANDIDATE_DIR}/proposed_rrd_queries.jsonl",
    f"{CANDIDATE_DIR}/replacements.jsonl", "drafts/rrd-audit-v2/executed_teacher_ids.json",
    "data/queries/rl/queries.jsonl", "data/queries/validation/queries.jsonl", "data/queries/test/queries.jsonl")


def lock_pilot_run(run: Path, settings: dict, root: Path = ROOT) -> None:
    """Bind resumable stage markers to settings and exact input/configuration bytes.

    Args: run contains materialized inputs/profiles; settings is the current launch record;
        root contains the approved source files. Only stop stage and start time may vary.
    Returns: None; create the lock once or verify its existing content.
    Raises: ValueError on drift, OSError on missing inputs. No source is rewritten.
    """
    sources = [root / name for name in LOCK_SOURCES]
    inputs = [run / "inputs" / name for name in
              ("replacements.jsonl", "build_pool.jsonl", "expected_routes.jsonl", "pilot_inputs_manifest.json")]
    inputs += [run / name for name in ("teacher-service.json", "student-service.json", "rrd-service.json")]
    value = {"settings": {key: value for key, value in settings.items() if key not in {"stop_after", "started_utc"}},
             "files_sha256": {str(path.resolve()): hashlib.sha256(path.read_bytes()).hexdigest()
                              for path in sources + inputs}}
    path = run / "pilot_run_lock.json"
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != value:
            raise ValueError("pilot resume settings or inputs changed; use a new run ID and preserve this run")
    else:
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def runtime_copy(source: Path, target: Path, **updates) -> dict:
    """Validate and write one runtime copy; refuse to overwrite or change identity fields."""
    if target.exists():
        raise SystemExit(f"{target} exists; runtime copies are write-once per run")
    if set(updates) - RUNTIME_ONLY:
        raise SystemExit(f"refusing to change non-runtime fields: {sorted(set(updates) - RUNTIME_ONLY)}")
    tracked = json.loads(source.read_text(encoding="utf-8"))
    value = {**tracked, **{key: item for key, item in updates.items() if item is not None}}
    config = ServiceConfig.model_validate(value)
    config.validate_ready()
    changed = {key for key in set(tracked) | set(value) if tracked.get(key) != value.get(key)}
    if changed - RUNTIME_ONLY:
        raise SystemExit(f"runtime copy changed protected fields: {sorted(changed - RUNTIME_ONLY)}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    return {"path": str(target), "changed_runtime_fields": sorted(changed)}


def main() -> None:
    """Write teacher-service.json, student-service.json and rrd-service.json into the run directory."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--teacher-port", type=int, default=8000)
    parser.add_argument("--student-port", type=int, default=8001)
    parser.add_argument("--teacher-concurrency", type=int, default=None)
    parser.add_argument("--student-concurrency", type=int, default=None)
    parser.add_argument("--teacher-timeout-seconds", type=float, default=None,
                        help="Per-request timeout for Teacher preparation calls")
    parser.add_argument("--rrd-timeout-seconds", type=float, default=None)
    args = parser.parse_args()
    run = args.run_dir.resolve()
    teacher = ROOT / "configs/models/teacher_service.json"
    teacher_url = f"http://127.0.0.1:{args.teacher_port}/v1"
    report = {
        "teacher_prepare": runtime_copy(teacher, run / "teacher-service.json", base_url=teacher_url,
                                        server_identity_path=str(run / "teacher-prepare-identity.json"),
                                        max_concurrency=args.teacher_concurrency,
                                        timeout_seconds=args.teacher_timeout_seconds),
        "student_prepare": runtime_copy(ROOT / "configs/models/student_service.json", run / "student-service.json",
                                        base_url=f"http://127.0.0.1:{args.student_port}/v1",
                                        max_concurrency=args.student_concurrency),
        "teacher_rrd_build": runtime_copy(teacher, run / "rrd-service.json", base_url=teacher_url,
                                          server_identity_path=str(run / "teacher-rrd-identity.json"),
                                          max_concurrency=args.teacher_concurrency,
                                          timeout_seconds=args.rrd_timeout_seconds),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
