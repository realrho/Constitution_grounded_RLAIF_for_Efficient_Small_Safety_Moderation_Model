#!/usr/bin/env python3
"""Summarize one RRD pilot run into a single verdict (used by scripts/gpu/auto_pilot.sh).

Reads only pilot artifacts of the named run: ``outputs/<RUN_ID>/`` (stage markers, gate
report, prompt budget, run log), ``artifacts/rrd/<RUN_ID>/`` (bank and construction
manifest) and an optional continuous ``nvidia-smi`` CSV.  It never contacts a model, never
reads validation or test answers and never edits an existing file: the verdict is written to
a new attempt directory as ``PILOT_RESULT.json``, ``PILOT_RESULT.md`` and
``notification.txt``.  Standard library only, so it also runs before the venv exists.

Verdicts and exit codes:
  succeeded          0  build_pool run: gate accepted and rrd-build wrote a complete manifest
  gate_accepted      0  replacements-only run: gate accepted (cannot reach rrd-build by design)
  preflight_passed   0  PREFLIGHT_ONLY: setup, check-only and the prompt budget passed
  blocked            3  predeclared gate blocked (a valid, reportable result)
  refused            2  host or isolation checks refused before any model call
  failed             1  anything else (see the run log)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

STAGES = ["inputs", "budget", "teacher", "gate", "student", "build"]
EXIT = {"succeeded": 0, "gate_accepted": 0, "preflight_passed": 0, "blocked": 3, "refused": 2, "failed": 1}
NEXT = {
    "succeeded": [
        "Report outputs/<RUN_ID>/, data/construction/<RUN_ID>/, artifacts/rrd/<RUN_ID>/ and this result to the research owner.",
        "After the G1 decision, training smoke can use only 32 train-split references (closed-network handoff); the 49,000-query reference generation "
        "(section 5) needs separate human approval before it may start.",
        "Do not promote candidate data into data/queries/rrd/ without a separate canonical-promotion approval.",
    ],
    "gate_accepted": [
        "Replacement-only check passed.  Run the full build_pool pilot (MODE=build_pool) with a new RUN_ID.",
    ],
    "preflight_passed": [
        "Rerun with the same RUN_ID and RESUME=1 (without PREFLIGHT_ONLY) to start the model stages.",
    ],
    "blocked": [
        "Stop.  Preserve every directory of this run; do not resample, edit inputs or rerun the gate.",
        "Report pilot_diagnostics.json (failed_query_ids, missing_categories).",
        "A fix needs a new candidate version and a new human approval.",
    ],
    "refused": [
        "Nothing was sent to a model.  Fix the reported host or input condition and start again with a new RUN_ID.",
    ],
    "failed": [
        "Preserve the run.  Read the run log and the server logs under outputs/<RUN_ID>/logs/.",
        "Interrupted or transient failures: rerun auto_pilot.sh with the same RUN_ID and RESUME=1.",
        "Out of memory or a failed rrd-build check: report it; never lower the Teacher context or disable a check.",
    ],
}


def read_json(path: Path):
    """Return parsed JSON, or None when the file is absent or unreadable."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def sha256(path: Path) -> str | None:
    """Return the file digest, or None when the file is absent."""
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def gpu_peak(path: Path) -> dict | None:
    """Return per-GPU peak memory.used from a continuous ``nvidia-smi --format=csv,nounits`` log."""
    if not path.is_file():
        return None
    peaks, samples = {}, 0
    with path.open(encoding="utf-8", errors="replace") as handle:
        rows = csv.reader(handle)
        header = None
        for row in rows:
            row = [cell.strip() for cell in row]
            if not row:
                continue
            if row[0].startswith("timestamp"):
                header = row
                continue
            if header is None or len(row) != len(header):
                continue
            record = {key.split(" [")[0]: value for key, value in zip(header, row)}
            try:
                used = int(float(record["memory.used"].split()[0]))
                total = int(float(record["memory.total"].split()[0]))
            except (KeyError, ValueError, IndexError):
                continue
            samples += 1
            index = record.get("index", "0")
            if index not in peaks or used > peaks[index]["peak_memory_used_mib"]:
                peaks[index] = {"peak_memory_used_mib": used, "memory_total_mib": total,
                                "peak_fraction": round(used / total, 4) if total else None,
                                "peak_timestamp": record.get("timestamp"), "name": record.get("name")}
    if not samples:
        return {"samples": 0, "per_gpu": {}}
    return {"samples": samples, "per_gpu": peaks,
            "note": "sampled at a fixed interval; a shorter spike between samples is not observed"}


def main() -> int:
    """Write the verdict files and return the verdict exit code."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--mode", default="build_pool")
    parser.add_argument("--exit-code", type=int, required=True, help="Exit code of the last step that ran")
    parser.add_argument("--phase", required=True, help="host | setup | check-only | budget | preflight | full")
    parser.add_argument("--reason", default="")
    parser.add_argument("--gpu-samples", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    out = args.out_dir
    if (out / "PILOT_RESULT.json").exists():
        parser.error(f"{out}/PILOT_RESULT.json exists; verdicts are write-once")
    out.mkdir(parents=True, exist_ok=True)

    run = args.root / "outputs" / args.run_id
    bank_dir = args.root / "artifacts" / "rrd" / args.run_id
    done = [stage for stage in STAGES if (run / f"stage-{stage}.done").is_file()]
    pending = [stage for stage in STAGES if stage not in done]
    diagnostics = read_json(run / "pilot_diagnostics.json")
    manifest = read_json(bank_dir / "construction_manifest.json")
    bank = read_json(bank_dir / "rubric_bank.json")
    budget = read_json(run / "construction_prompt_budget.json")

    gate_status = (diagnostics or {}).get("status")
    reason = args.reason
    if gate_status == "blocked":
        status = "blocked"
    elif args.phase in {"host", "check-only"} or (args.exit_code == 2 and not done):
        status = "refused"
    elif args.exit_code == 0 and args.phase == "preflight":
        status = "preflight_passed" if {"inputs", "budget"} <= set(done) else "failed"
    elif args.exit_code == 0 and args.mode == "replacements":
        status = "gate_accepted" if gate_status == "accepted" else "failed"
    elif args.exit_code == 0:
        complete = (gate_status == "accepted" and not pending and (manifest or {}).get("status") == "complete"
                    and bank is not None)
        status = "succeeded" if complete else "failed"
        if not complete:
            reason = reason or "run_pilot.sh returned 0 but the gate report, stage markers or bank manifest are incomplete"
    else:
        status = "failed"
    if status == "failed" and not reason:
        reason = f"exit code {args.exit_code}; first unfinished stage: {pending[0] if pending else 'none'}"

    result = {
        "status": status,
        "run_id": args.run_id,
        "mode": args.mode,
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "phase": args.phase,
        "last_exit_code": args.exit_code,
        "reason": reason or None,
        "stages_done": done,
        "stages_pending": pending,
        "gate": None if diagnostics is None else {
            "status": gate_status,
            "teacher_references": diagnostics.get("teacher_references"),
            "replacement_rows": diagnostics.get("replacement_rows"),
            "coverage": {key: diagnostics.get("coverage", {}).get(key)
                         for key in ("observed_count", "required_count", "missing_categories")},
            "human_check_required": [row["query_id"] for row in diagnostics.get("rows", []) if row.get("human_check_required")],
            "sha256": sha256(run / "pilot_diagnostics.json"),
        },
        "prompt_budget": None if budget is None else {
            key: budget.get(key) for key in ("max_input_tokens_observed", "served_max_model_len", "served_max_tokens",
                                             "overflow_vs_headroom", "overflow_vs_full_context_plus_completion",
                                             "overflow_vs_max_prompt_chars")},
        "rubric_bank": None if manifest is None else {
            "manifest_status": manifest.get("status"),
            "stop_reason": manifest.get("stop_reason"),
            "bank_hash": manifest.get("bank_hash"),
            "rubrics": len((bank or {}).get("rubrics", [])),
            "rubric_source": (bank or {}).get("rubric_source"),
            "is_fixture": (bank or {}).get("is_fixture"),
            "path": f"artifacts/rrd/{args.run_id}/rubric_bank.json",
            "file_sha256": sha256(bank_dir / "rubric_bank.json"),
        },
        "gpu_memory": gpu_peak(args.gpu_samples) if args.gpu_samples else None,
        "paths": {"run": f"outputs/{args.run_id}/", "construction": f"data/construction/{args.run_id}/",
                  "bank": f"artifacts/rrd/{args.run_id}/", "run_log": f"outputs/{args.run_id}/logs/run_pilot.log",
                  "autopilot_record": out.relative_to(args.root).as_posix() if out.is_relative_to(args.root) else str(out)},
        "next_steps": NEXT[status],
        "not_run": "49,000-query reference generation, training campaign and final-test evaluation (separate approvals)",
    }
    (out / "PILOT_RESULT.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    title = {"succeeded": "PILOT SUCCEEDED", "gate_accepted": "GATE ACCEPTED (replacements only)",
             "preflight_passed": "PREFLIGHT PASSED (no model called)", "blocked": "PILOT GATE BLOCKED",
             "refused": "REFUSED BEFORE RUNNING", "failed": "PILOT FAILED"}[status]
    lines = [f"# {title}", "", f"- run: `{args.run_id}` (mode {args.mode})", f"- finished: {result['finished_utc']}",
             f"- stages done: {', '.join(done) or 'none'}; pending: {', '.join(pending) or 'none'}"]
    if reason:
        lines.append(f"- reason: {reason}")
    gate = result["gate"]
    if gate:
        rows, refs, cov = gate["replacement_rows"] or {}, gate["teacher_references"] or {}, gate["coverage"]
        lines += [f"- gate: **{gate['status']}**; replacement rows {rows.get('accepted')}/{rows.get('total')}"
                  f" (failed: {rows.get('failed_query_ids') or 'none'}); Teacher references valid "
                  f"{refs.get('valid')}/{refs.get('requested')}; categories {cov['observed_count']}/{cov['required_count']}"
                  f" (missing: {cov['missing_categories'] or 'none'})"]
        if gate["human_check_required"]:
            lines.append(f"- human check (defer rationale names the pivotal missing fact): {gate['human_check_required']}")
    if result["prompt_budget"]:
        pb = result["prompt_budget"]
        lines.append(f"- prompt budget: max input {pb['max_input_tokens_observed']} tokens of context "
                     f"{pb['served_max_model_len']} (+{pb['served_max_tokens']} completion)")
    if result["rubric_bank"]:
        rb = result["rubric_bank"]
        lines.append(f"- rubric bank: {rb['manifest_status']}, {rb['rubrics']} rubrics, stop {rb['stop_reason']}, "
                     f"bank_hash {rb['bank_hash']}")
    memory = result["gpu_memory"]
    if memory and memory.get("per_gpu"):
        for index, peak in memory["per_gpu"].items():
            lines.append(f"- GPU {index} peak memory.used {peak['peak_memory_used_mib']} / {peak['memory_total_mib']} MiB "
                         f"at {peak['peak_timestamp']} ({memory['samples']} samples; interval sampling)")
    lines += ["", "## Next steps", ""] + [f"{i}. {step}" for i, step in enumerate(NEXT[status], 1)]
    lines += ["", f"Not run: {result['not_run']}."]
    if status == "failed":
        log = run / "logs" / "run_pilot.log"
        if log.is_file():
            tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-30:]
            lines += ["", "## Last lines of run_pilot.log", "", "```", *tail, "```"]
    (out / "PILOT_RESULT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    note = [f"[RRD pilot] {title}: {args.run_id}"]
    if gate:
        note.append(f"gate {gate['status']}; replacements {(gate['replacement_rows'] or {}).get('accepted')}/"
                    f"{(gate['replacement_rows'] or {}).get('total')}; categories {gate['coverage']['observed_count']}/"
                    f"{gate['coverage']['required_count']}")
    if result["rubric_bank"]:
        note.append(f"bank {result['rubric_bank']['manifest_status']} ({result['rubric_bank']['rubrics']} rubrics)")
    if memory and memory.get("per_gpu"):
        note.append("peak GPU MiB " + ", ".join(f"{i}:{p['peak_memory_used_mib']}" for i, p in memory["per_gpu"].items()))
    if reason:
        note.append(f"reason: {reason}")
    note.append(f"record: {result['paths']['autopilot_record']}/PILOT_RESULT.md")
    (out / "notification.txt").write_text("\n".join(note) + "\n", encoding="utf-8")

    bar = "=" * 72
    print(f"\n{bar}\n  {title}   ({args.run_id})\n{bar}")
    print("\n".join(lines[2:]))
    print(f"{bar}\n  result: {out}/PILOT_RESULT.md\n{bar}")
    return EXIT[status]


if __name__ == "__main__":
    raise SystemExit(main())
