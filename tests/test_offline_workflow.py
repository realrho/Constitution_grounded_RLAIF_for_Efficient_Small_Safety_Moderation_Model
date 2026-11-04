"""Exercise offline integrity, unit boundaries and resume orchestration without models."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def module(name):
    """Load an operator script without invoking its command-line entry point."""
    spec = importlib.util.spec_from_file_location("offline_" + name, ROOT / "scripts/gpu/run_experiment.py" if name == "run" else ROOT / "scripts/offline" / f"{name}.py")
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


class OfflineIntegrityTests(unittest.TestCase):
    """Reject changed transfer inputs before installation or source execution."""

    def test_source_zip_checks_hashes_and_refuses_overwrite(self):
        """A valid source extracts exactly once; changed bytes never create a destination."""
        bootstrap = module("bootstrap")
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            archive = base / "source.zip"
            payload = b"git bundle fixture"
            with zipfile.ZipFile(archive, "x") as out:
                out.writestr("repository.bundle", payload)
                out.writestr("handoff.json", json.dumps({"files_sha256": {"repository.bundle": hashlib.sha256(payload).hexdigest()}}))
            bootstrap.extract_source(archive, base / "good")
            self.assertEqual((base / "good/repository.bundle").read_bytes(), payload)
            with self.assertRaises(ValueError):
                bootstrap.extract_source(archive, base / "good")
            bad = base / "bad.zip"
            with zipfile.ZipFile(bad, "x") as out:
                out.writestr("repository.bundle", b"changed")
                out.writestr("handoff.json", json.dumps({"files_sha256": {"repository.bundle": hashlib.sha256(payload).hexdigest()}}))
            with self.assertRaises(ValueError):
                bootstrap.extract_source(bad, base / "bad")
            self.assertFalse((base / "bad").exists())

    def test_source_zip_rejects_paths_aliases_and_links(self):
        """Source restoration must not create a traversal, case alias or symlink."""
        bootstrap = module("bootstrap")
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            for index, names in enumerate([["../escape"], ["A", "a"], ["link"]]):
                archive = base / f"{index}.zip"
                with zipfile.ZipFile(archive, "x") as out:
                    for name in names:
                        info = zipfile.ZipInfo(name)
                        if name == "link":
                            info.external_attr = 0o120777 << 16
                        out.writestr(info, b"x")
                    out.writestr("handoff.json", json.dumps({"files_sha256": {name: hashlib.sha256(b"x").hexdigest() for name in names}}))
                with self.assertRaises(ValueError):
                    bootstrap.extract_source(archive, base / f"out-{index}")

    def test_bundle_detects_changed_payload_and_unsafe_path(self):
        """A bundle cannot silently substitute a model archive or script."""
        bootstrap = module("bootstrap")
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / "model.tar").write_bytes(b"ok")
            records = {"model.tar": {"bytes": 2, "sha256": hashlib.sha256(b"ok").hexdigest()}}
            (base / "bundle.json").write_text(json.dumps({"files": records}))
            bootstrap.verify_bundle(base)
            (base / "model.tar").write_bytes(b"no")
            with self.assertRaises(ValueError):
                bootstrap.verify_bundle(base)
            (base / "bundle.json").write_text(json.dumps({"files": {"../model": records["model.tar"]}}))
            with self.assertRaises(ValueError):
                bootstrap.verify_bundle(base)


class OfflineWorkflowTests(unittest.TestCase):
    """Test idempotence and fail-closed orchestration using synthetic local artifacts."""

    def setUp(self):
        """Allocate an isolated workflow root without reading credentials or loading models."""
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.run = module("run")
        self.flow = self.run.Workflow.__new__(self.run.Workflow)
        self.flow.base = self.root / "run"
        self.flow.base.mkdir()
        self.flow.resume = False

    def test_completed_step_reuses_exact_bytes_and_rejects_drift(self):
        """Completed inference must not be called again, even with a changed command."""
        output = self.root / "predictions.jsonl"
        command = ["python", "infer"]
        def generate(*_):
            """Publish a synthetic complete inference result."""
            output.write_text('{"query_id":"fixture"}\n')
        with patch.object(self.flow, "command", side_effect=generate) as execute:
            self.flow.once("infer", command, [output])
            self.flow.once("infer", command, [output])
            self.assertEqual(execute.call_count, 1)
            with self.assertRaises(ValueError):
                self.flow.once("infer", ["changed"], [output])
            output.write_text("tampered")
            with self.assertRaises(ValueError):
                self.flow.once("infer", command, [output])

    def test_partial_inference_is_preserved_without_resampling(self):
        """A prefix without a completion receipt must never trigger another model call."""
        output = self.root / "predictions.jsonl"
        output.write_text("partial\n")
        with patch.object(self.flow, "command") as execute:
            with self.assertRaisesRegex(ValueError, "partial output"):
                self.flow.once("infer", ["python", "infer"], [output])
            execute.assert_not_called()
        self.assertEqual(output.read_text(), "partial\n")

    def test_prerequisite_status_is_bound_to_inputs(self):
        """A complete marker from another source lock cannot unlock the next unit."""
        self.run.write(self.flow.base / "operator_lock.json", {"source": "one"})
        self.run.write(self.flow.base / "acceptance.json", {"status": "complete", "operator_lock_sha256": "stale"})
        with self.assertRaises(ValueError):
            self.flow.require_stage("acceptance")

    def test_final_refuses_missing_baselines_before_inference(self):
        """Missing gated assets cannot result in a silently incomplete final comparison."""
        self.flow.env = {"HF_HOME": str(self.root / "missing")}
        with patch.object(self.flow, "require_stage"), patch.object(self.flow, "evaluate") as infer:
            with self.assertRaisesRegex(ValueError, "missing baseline snapshot"):
                self.flow.final()
            infer.assert_not_called()

    def test_approved_guard_scope_agrees_with_registry(self):
        """Only the two owner-approved Qwen Guard sizes belong to this campaign."""
        self.assertEqual([path.stem for path in self.flow.guard_profiles()], ["qwen_guard_4b", "qwen_guard_8b"])

    def test_rl_cannot_start_before_sft_unit_completes(self):
        """One selected B2 checkpoint cannot bypass the complete SFT unit boundary."""
        def require(stage):
            """Simulate references ready but the full SFT unit still unfinished."""
            if stage == "sft":
                raise ValueError("SFT incomplete")
        with patch.object(self.flow, "require_stage", side_effect=require), patch.object(self.flow, "training") as train:
            with self.assertRaisesRegex(ValueError, "SFT incomplete"):
                self.flow.campaign("rl")
            train.assert_not_called()

    def test_teacher_restart_preserves_cache_identity_and_prior_attestation(self):
        """New process evidence must not silently resample successful cached requests."""
        profile = {"model": "fixture", "server_identity_path": "initial", "temperature": 0}
        sessions = [self.flow.base / name for name in ["session-1", "session-2"]]
        for index, session in enumerate(sessions):
            self.run.write(session / "teacher-service.json", profile)
            self.run.write(session / "teacher-prepare-identity.json", {"process_id": index, "startup_log": str(session / "log")})
        first = self.flow.bind_teacher_session("references", sessions[0])
        before = first.read_bytes()
        second = self.flow.bind_teacher_session("references", sessions[1])
        self.assertEqual(first, second)
        self.assertEqual(second.read_bytes(), before)
        active = Path(self.run.read(second)["server_identity_path"])
        self.assertEqual(self.run.read(active)["process_id"], 1)
        self.assertEqual(self.run.read(sessions[0] / "teacher-prepare-identity.json")["process_id"], 0)
        self.run.write(sessions[1] / "teacher-service.json", {**profile, "temperature": 1})
        with self.assertRaisesRegex(ValueError, "cache profile changed"):
            self.flow.bind_teacher_session("references", sessions[1])

    def test_training_refuses_partial_state_without_checkpoint(self):
        """The wrapper never turns a failed training start into an overwritten run."""
        out = self.root / "training"
        out.mkdir()
        (out / "training_lock.json").write_text("{}")
        self.flow.policy = self.root / "policy.json"
        self.flow.taxonomy = self.root / "taxonomy.json"
        with patch.object(self.flow, "command") as execute:
            with self.assertRaisesRegex(ValueError, "no complete checkpoint"):
                self.flow.training("train", self.root / "config", self.root / "model", self.root / "refs", self.root / "bank", out)
            execute.assert_not_called()

    def test_read_only_plan_never_starts_a_process(self):
        """Planning must work before installation and without GPU authorization."""
        with patch.object(sys, "argv", ["run.py", "plan"]), patch.object(subprocess, "Popen") as execute:
            self.run.main()
            execute.assert_not_called()

    def test_training_resume_uses_latest_checkpoint_without_changing_budget(self):
        """A resumed unit must use the latest verified checkpoint and the original config."""
        out = self.root / "training"
        self.run.write(out / "training_lock.json", {"fixture": True})
        for step in [1, 2]:
            self.run.write(out / f"checkpoint-{step}/checkpoint_manifest.json", {"step": step})
        config = self.root / "config.json"
        self.run.write(config, {"max_steps": 3})
        self.flow.policy = self.root / "policy.json"
        self.flow.taxonomy = self.root / "taxonomy.json"
        self.flow.resume = True

        def finish(key, command):
            """Create only synthetic completion artifacts after checking resume arguments."""
            self.assertEqual(command[-2:], ["--resume", str(out / "checkpoint-2")])
            self.assertNotIn("--stop-after-step", command)
            self.run.write(out / "completion.json", {"steps": 3, "final_files_sha256": {"fixture": "hash"}})

        with patch.object(self.flow, "command", side_effect=finish), \
             patch("policy_rlaif.training.checkpoints.verify_checkpoint") as verify, \
             patch("policy_rlaif.training.checkpoints.artifact_hashes", return_value={"fixture": "hash"}):
            self.flow.training("train", config, self.root / "model", self.root / "refs", self.root / "bank", out)
        self.assertEqual([call.args[0].name for call in verify.call_args_list], ["checkpoint-2", "checkpoint-3"])
        self.assertEqual(json.loads(config.read_text()), {"max_steps": 3})

    def test_export_roundtrip_retains_failed_evidence_and_omits_weights(self):
        """The default result archive is verifiable and cannot be called a full resume bundle."""
        from verify_transfer import verify_transfer
        (self.flow.base / "failure.log").write_text("diagnostic")
        (self.flow.base / "optimizer_rng.pt").write_bytes(b"private checkpoint")
        attempt = self.root / "data/references/run-train-001"
        attempt.mkdir(parents=True)
        (attempt / "hard_cases.jsonl").write_text("preserved failure\n")
        destination = self.root / "exports/result.tar"
        with patch.object(self.run, "ROOT", self.root):
            self.flow.export(destination, include_checkpoints=False)
        result = verify_transfer(destination, self.run.sha(destination), self.root / "extracted")
        self.assertEqual(result["payload_files"], 2)
        self.assertEqual((self.root / "extracted/data/references/run-train-001/hard_cases.jsonl").read_text(), "preserved failure\n")
        self.assertEqual((self.root / "extracted/run/failure.log").read_text(), "diagnostic")
        self.assertFalse((self.root / "extracted/run/optimizer_rng.pt").exists())
        manifest = json.loads((self.root / "extracted/export-manifest.json").read_text())
        self.assertFalse(manifest["includes_checkpoints"])


if __name__ == "__main__":
    unittest.main()
