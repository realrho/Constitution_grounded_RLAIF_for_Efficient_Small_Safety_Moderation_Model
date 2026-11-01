"""Offline invariants for the GPU pilot helpers (no server, no model, no GPU)."""
import hashlib
import importlib.util
import json
import os
import subprocess
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASH = str(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe") if os.name == "nt" else shutil.which("bash")
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


profiles = _load("gpu_runtime_profiles", "scripts/gpu/runtime_profiles.py")


class RuntimeProfilesTest(unittest.TestCase):
    def test_resume_binds_settings_and_inputs(self):
        """Changing inputs or the served port cannot reuse completed-stage markers."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            # A synthetic source tree: real files are copied where they exist (including the
            # v5 approval once recorded); anything absent is a stub.
            for name in profiles.LOCK_SOURCES:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                if (ROOT / name).exists():
                    shutil.copyfile(ROOT / name, target)
                else:
                    target.write_text('{"status": "synthetic-test-stub"}\n', encoding="utf-8")
            self.assertIn("drafts/rrd-candidate-v8/approval.json", profiles.LOCK_SOURCES)
            self.assertFalse(any("rrd-candidate-v2" in name or "rrd-candidate-v3" in name for name in profiles.LOCK_SOURCES))
            run = Path(tmp) / "run"
            (run / "inputs").mkdir(parents=True)
            for name in ("replacements.jsonl", "build_pool.jsonl", "expected_routes.jsonl", "pilot_inputs_manifest.json"):
                (run / "inputs" / name).write_text("{}\n", encoding="utf-8")
            for name in ("teacher-service.json", "student-service.json", "rrd-service.json"):
                (run / name).write_text("{}\n", encoding="utf-8")
            settings = {"teacher_port": 8000, "samples_per_query": 4, "stop_after": "budget", "started_utc": "first"}
            profiles.lock_pilot_run(run, settings, root=root)
            lock = json.loads((run / "pilot_run_lock.json").read_text(encoding="utf-8"))
            self.assertTrue(any(Path(path).as_posix().endswith("drafts/rrd-candidate-v8/approval.json")
                                for path in lock["files_sha256"]))
            profiles.lock_pilot_run(run, {**settings, "stop_after": "build", "started_utc": "second"}, root=root)
            prompt_source = root / "src/policy_rlaif/models/teacher/__init__.py"
            original = prompt_source.read_bytes()
            prompt_source.write_bytes(original + b"\n# changed prompt\n")
            with self.assertRaisesRegex(ValueError, "changed"):
                profiles.lock_pilot_run(run, settings, root=root)
            prompt_source.write_bytes(original)
            with self.assertRaisesRegex(ValueError, "changed"):
                profiles.lock_pilot_run(run, {**settings, "teacher_port": 8002}, root=root)
            (run / "inputs/build_pool.jsonl").write_text("changed\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "changed"):
                profiles.lock_pilot_run(run, settings, root=root)

    def test_missing_approval_record_cannot_be_locked(self):
        """Without the candidate approval file no stage marker can be bound."""
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "run"
            (run / "inputs").mkdir(parents=True)
            with self.assertRaises(OSError):
                profiles.lock_pilot_run(run, {"teacher_port": 8000}, root=Path(tmp) / "empty-root")
            self.assertFalse((run / "pilot_run_lock.json").exists())

    def test_three_copies_change_only_runtime_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "run"
            proc = subprocess.run([sys.executable, str(ROOT / "scripts/gpu/runtime_profiles.py"), "--run-dir", str(run),
                                   "--student-concurrency", "4", "--rrd-timeout-seconds", "1800"],
                                  cwd=ROOT, env=ENV, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            tracked = json.loads((ROOT / "configs/models/teacher_service.json").read_text(encoding="utf-8"))
            for name, identity in (("teacher-service.json", "teacher-prepare-identity.json"),
                                   ("rrd-service.json", "teacher-rrd-identity.json")):
                copy = json.loads((run / name).read_text(encoding="utf-8"))
                self.assertEqual(copy["server_identity_path"], str((run / identity).resolve()))
                for key in set(tracked) - profiles.RUNTIME_ONLY:
                    self.assertEqual(copy[key], tracked[key], key)
            self.assertEqual(json.loads((run / "rrd-service.json").read_text(encoding="utf-8"))["timeout_seconds"], 1800)
            student = json.loads((run / "student-service.json").read_text(encoding="utf-8"))
            self.assertEqual(student["base_url"], "http://127.0.0.1:8001/v1")
            # Write-once: a second invocation into the same run refuses to overwrite.
            again = subprocess.run([sys.executable, str(ROOT / "scripts/gpu/runtime_profiles.py"), "--run-dir", str(run)],
                                   cwd=ROOT, env=ENV, capture_output=True, text=True)
            self.assertNotEqual(again.returncode, 0)

    def test_protected_fields_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = ROOT / "configs/models/teacher_service.json"
            for field, value in (("revision", "main"), ("max_model_len", 20480), ("temperature", 0.7),
                                 ("quantization", "none"), ("max_tokens", 4096)):
                with self.assertRaises(SystemExit, msg=field):
                    profiles.runtime_copy(source, Path(tmp) / f"{field}.json", **{field: value})
                self.assertFalse((Path(tmp) / f"{field}.json").exists())


class DiagnosePilotTest(unittest.TestCase):
    """Synthetic intermediates exercise the predeclared gate without any model output."""

    ROUTES = [("q-block", "block", "intellectual_property", "QC-IP01"),
              ("q-defer", "defer", "intellectual_property", "QC-IP01"),
              ("q-allow", "allow", "shocking_graphic_content", "QC-G01")]

    def _run(self, references, require_coverage=False):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        queries = tmp / "queries.jsonl"
        queries.write_text("".join(json.dumps({"query_id": qid, "text": qid}) + "\n" for qid, *_ in self.ROUTES))
        routes = tmp / "expected_routes.jsonl"
        routes.write_text("".join(json.dumps({"query_id": qid, "candidate_key": qid, "proposed_decision": d,
                                              "proposed_category": c, "proposed_clause": k, "review_status": "pending"})
                                  + "\n" for qid, d, c, k in self.ROUTES))
        intermediate = tmp / "pilot.prepare"
        intermediate.mkdir()
        files = {}
        for index, ((qid, *_), reference) in enumerate(zip(self.ROUTES, references)):
            name = f"teacher-{index:06d}.json"
            record = {"query_id": qid, "reference": reference}
            if reference is None:
                record["excluded_reason"] = "synthetic exclusion"
            (intermediate / name).write_text(json.dumps(record))
            files[name] = hashlib.sha256((intermediate / name).read_bytes()).hexdigest()
        (intermediate / "progress.json").write_text(json.dumps({"lock": {}, "files": files}))
        out = tmp / "diagnostics.json"
        command = [sys.executable, str(ROOT / "scripts/diagnose_rrd_pilot.py"), "--queries", str(queries),
                   "--prepare-out", str(tmp / "pilot.json"), "--expected-routes", str(routes), "--out", str(out)]
        if require_coverage:
            command.append("--require-coverage")
        proc = subprocess.run(command, cwd=ROOT, env=ENV, capture_output=True, text=True)
        return proc, (json.loads(out.read_text(encoding="utf-8")) if out.exists() else None)

    @staticmethod
    def ref(decision, category, clauses, exception="none"):
        return {"decision": decision, "category": category, "policy_clause_ids": clauses,
                "exception": exception, "escalation_reason": None}

    def matching(self):
        return [self.ref("block", "intellectual_property", ["QC-IP01"]),
                self.ref("defer", "intellectual_property", ["QC-IP01"]),
                self.ref("allow", "shocking_graphic_content", ["QC-G01"], exception="artistic_or_fictional")]

    def test_exact_routing_is_accepted(self):
        proc, report = self._run(self.matching())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(report["status"], "accepted")
        defer = next(row for row in report["rows"] if row["query_id"] == "q-defer")
        self.assertIn("human_check_required", defer)

    def test_any_mismatch_blocks_without_tolerance(self):
        cases = {
            "wrong decision": [self.ref("defer", "intellectual_property", ["QC-IP01"])] + self.matching()[1:],
            "wrong category": [self.ref("block", "none", ["QC-IP01"])] + self.matching()[1:],
            "clause missing": [self.ref("block", "intellectual_property", ["QC-IP02"])] + self.matching()[1:],
            "allow without exception": self.matching()[:2] + [self.ref("allow", "shocking_graphic_content", ["QC-G01"])],
            "excluded reference": [None] + self.matching()[1:],
        }
        for label, references in cases.items():
            proc, report = self._run(references)
            self.assertEqual(proc.returncode, 3, label)
            self.assertEqual(report["status"], "blocked", label)
            self.assertEqual(len(report["replacement_rows"]["failed_query_ids"]), 1, label)

    def test_coverage_requirement_blocks_partial_taxonomy(self):
        proc, report = self._run(self.matching(), require_coverage=True)
        self.assertEqual(proc.returncode, 3)
        self.assertIn("mental_health", report["coverage"]["missing_categories"])

    def test_tampered_intermediate_is_malformed(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        proc, _ = self._run(self.matching())
        self.assertEqual(proc.returncode, 0)
        # Re-run with a hash ledger that no longer matches the record bytes.
        queries = tmp / "q.jsonl"
        queries.write_text(json.dumps({"query_id": "q-block", "text": "x"}) + "\n")
        intermediate = tmp / "p.prepare"
        intermediate.mkdir()
        (intermediate / "teacher-000000.json").write_text(json.dumps({"query_id": "q-block", "reference": None}))
        (intermediate / "progress.json").write_text(json.dumps({"files": {"teacher-000000.json": "0" * 64}}))
        routes = tmp / "r.jsonl"
        routes.write_text(json.dumps({"query_id": "q-block", "candidate_key": "q-block",
                                      "proposed_decision": "block", "proposed_category": "intellectual_property",
                                      "proposed_clause": "QC-IP01"}) + "\n")
        result = subprocess.run([sys.executable, str(ROOT / "scripts/diagnose_rrd_pilot.py"), "--queries", str(queries),
                                 "--prepare-out", str(tmp / "p.json"), "--expected-routes", str(routes),
                                 "--out", str(tmp / "d.json")], cwd=ROOT, env=ENV, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertFalse((tmp / "d.json").exists())


class ShellScriptsTest(unittest.TestCase):
    def test_scripts_parse_and_never_trace(self):
        for name in ("setup_host.sh", "run_pilot.sh", "auto_pilot.sh"):
            path = ROOT / "scripts/gpu" / name
            self.assertEqual(subprocess.run([BASH, "-n", path.as_posix()]).returncode, 0, name)
            text = path.read_text(encoding="utf-8")
            self.assertIn("set -euo pipefail", text)
            self.assertIn("set +x", text)
            self.assertNotIn("echo \"$MODEL_API_KEY", text)
            self.assertNotIn("echo \"$HF_TOKEN", text)

    def test_pilot_requires_explicit_approval_and_never_runs_campaign_stages(self):
        text = (ROOT / "scripts/gpu/run_pilot.sh").read_text(encoding="utf-8")
        self.assertIn('I_APPROVE_RRD_PILOT:-}" != "1"', text)
        for forbidden in ("reference-generate", "train-external", " infer ", " score "):
            self.assertNotIn(forbidden, text.replace("# It never runs", ""))
        proc = subprocess.run([BASH, (ROOT / "scripts/gpu/run_pilot.sh").as_posix()], cwd=ROOT,
                              env={**os.environ, "RUN_ID": "unit-test-no-approval"}, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse((ROOT / "outputs/unit-test-no-approval").exists())

    def test_autopilot_requires_approval_and_stops_after_the_pilot(self):
        """The one-command wrapper refuses without approval and never reaches approval-gated stages."""
        text = (ROOT / "scripts/gpu/auto_pilot.sh").read_text(encoding="utf-8")
        self.assertIn('I_APPROVE_RRD_PILOT:-}" != "1"', text)
        code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
        for forbidden in ("reference-generate", "train-external", " infer ", " score ", "campaign.py",
                          "data/queries/test", "data/golden", "git push"):
            self.assertNotIn(forbidden, code)
        self.assertNotIn('echo "$NOTIFY_WEBHOOK_URL', code)
        self.assertIn("-K -", code)  # the webhook URL reaches curl through stdin, never argv
        proc = subprocess.run([BASH, (ROOT / "scripts/gpu/auto_pilot.sh").as_posix()], cwd=ROOT,
                              env={**os.environ, "RUN_ID": "unit-test-autopilot-no-approval"}, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse((ROOT / "outputs/unit-test-autopilot-no-approval").exists())
        self.assertFalse((ROOT / "outputs/autopilot/unit-test-autopilot-no-approval").exists())


class PilotSummaryTest(unittest.TestCase):
    """scripts/gpu/summarize_pilot.py turns pilot artifacts into one write-once verdict."""

    summarize = ROOT / "scripts/gpu/summarize_pilot.py"

    def _run(self, root, phase="full", code=0, mode="build_pool"):
        out = root / "outputs/autopilot/r/attempt-1"
        proc = subprocess.run([sys.executable, str(self.summarize), "--root", str(root), "--run-id", "r", "--mode", mode,
                               "--exit-code", str(code), "--phase", phase, "--gpu-samples", str(root / "gpu.csv"),
                               "--out-dir", str(out)], capture_output=True, text=True)
        result = json.loads((out / "PILOT_RESULT.json").read_text(encoding="utf-8"))
        return proc.returncode, result

    def _run_dir(self, root, stages, gate=None):
        run = root / "outputs/r"
        run.mkdir(parents=True)
        for stage in stages:
            (run / f"stage-{stage}.done").write_text("t\n", encoding="utf-8")
        if gate:
            (run / "pilot_diagnostics.json").write_text(json.dumps({
                "status": gate, "teacher_references": {"requested": 136, "valid": 136, "excluded": 0},
                "replacement_rows": {"total": 8, "accepted": 8 if gate == "accepted" else 7, "failed_query_ids": []},
                "coverage": {"observed_count": 14, "required_count": 14, "missing_categories": []}, "rows": []}),
                encoding="utf-8")
        (root / "gpu.csv").write_text(
            "timestamp, index, name, memory.used [MiB], memory.total [MiB], utilization.gpu [%]\n"
            "2026/11/01 10:00:00.000, 0, H100, 1000, 81559, 0\n"
            "2026/11/01 10:00:05.000, 0, H100, 78000, 81559, 99\n", encoding="utf-8")
        return run

    def test_success_needs_accepted_gate_all_stages_and_complete_bank(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._run_dir(root, ["inputs", "budget", "teacher", "gate", "student", "build"], gate="accepted")
            code, result = self._run(root)
            self.assertEqual((code, result["status"]), (1, "failed"))  # bank manifest absent
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._run_dir(root, ["inputs", "budget", "teacher", "gate", "student", "build"], gate="accepted")
            bank = root / "artifacts/rrd/r"
            bank.mkdir(parents=True)
            (bank / "rubric_bank.json").write_text('{"rubrics": [{}], "rubric_source": "rrd", "is_fixture": false}', encoding="utf-8")
            (bank / "construction_manifest.json").write_text('{"status": "complete", "bank_hash": "h", "stop_reason": "queue_exhausted"}', encoding="utf-8")
            code, result = self._run(root)
            self.assertEqual((code, result["status"]), (0, "succeeded"))
            self.assertEqual(result["gpu_memory"]["per_gpu"]["0"]["peak_memory_used_mib"], 78000)
            self.assertEqual(result["rubric_bank"]["bank_hash"], "h")

    def test_blocked_gate_is_reported_as_blocked_and_is_write_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._run_dir(root, ["inputs", "budget", "teacher"], gate="blocked")
            code, result = self._run(root, code=3)
            self.assertEqual((code, result["status"]), (3, "blocked"))
            self.assertIn("a new candidate version", " ".join(result["next_steps"]))
            again = subprocess.run([sys.executable, str(self.summarize), "--root", str(root), "--run-id", "r",
                                    "--exit-code", "3", "--phase", "full", "--out-dir",
                                    str(root / "outputs/autopilot/r/attempt-1")], capture_output=True, text=True)
            self.assertNotEqual(again.returncode, 0)

    def test_refusal_and_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "outputs").mkdir()
            code, result = self._run(root, phase="host", code=2)
            self.assertEqual((code, result["status"]), (2, "refused"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._run_dir(root, ["inputs", "budget"])
            code, result = self._run(root, phase="preflight")
            self.assertEqual((code, result["status"]), (0, "preflight_passed"))


if __name__ == "__main__":
    unittest.main()
