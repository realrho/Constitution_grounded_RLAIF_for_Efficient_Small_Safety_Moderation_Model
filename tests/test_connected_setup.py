"""Check connected setup boundaries with synthetic downloads and no GPU/model calls."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def module(filename):
    """Import an operator module without invoking its CLI entry point."""
    spec = importlib.util.spec_from_file_location("connected_setup_test", ROOT / "scripts/gpu" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ConnectedSetupTests(unittest.TestCase):
    """Protect pinned downloads, environment checks and fresh-clone acceptance inputs."""

    def test_profile_inventory_includes_four_approved_models(self):
        """Model downloads must reflect the fixed Teacher/Student and Qwen-only B1 scope."""
        setup = module("setup_experiment.py")
        self.assertEqual([p["model"] for p in setup.model_profiles()], ["Qwen/Qwen3.8-27B", "Qwen/Qwen3.5-4B",
                         "Qwen/Qwen3Guard-Gen-4B", "Qwen/Qwen3Guard-Gen-8B"])

    def test_snapshot_verifies_both_git_metadata_and_lfs_weights(self):
        """A matching filename/revision alone cannot validate changed model bytes."""
        setup = module("setup_experiment.py")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            metadata, weights = b'{"fixture":true}', b"small fixture weight"
            (root / "config.json").write_bytes(metadata)
            (root / "weights.bin").write_bytes(weights)
            siblings = [{"rfilename": "config.json", "size": len(metadata),
                         "blobId": hashlib.sha1(f"blob {len(metadata)}\0".encode() + metadata).hexdigest()},
                        {"rfilename": "weights.bin", "size": len(weights), "lfs": {"sha256": hashlib.sha256(weights).hexdigest()}}]
            info = {"sha": "revision", "siblings": siblings}
            self.assertEqual(len(setup.verify_snapshot(root, info, "revision")), 2)
            (root / "weights.bin").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                setup.verify_snapshot(root, info, "revision")
            with self.assertRaises(ValueError):
                setup.verify_snapshot(root, info, "different-revision")
            with self.assertRaisesRegex(ValueError, "unsafe"):
                setup.verify_snapshot(root, {"sha": "r", "siblings": [{"rfilename": "../outside"}]}, "r")

    def test_dependency_locks_match_training_pins_and_cuda_builds(self):
        """Online installation must not silently choose the newer default CUDA/ML stack."""
        import tomllib
        client = (ROOT / "configs/dependencies/client.txt").read_text().splitlines()
        serving = (ROOT / "configs/dependencies/serving.txt").read_text().splitlines()
        self.assertIn("torch==2.9.1", client)
        self.assertIn("torch==2.10.0", serving)
        self.assertIn("nvidia-cuda-runtime-cu12==12.8.90", client)
        self.assertIn("nvidia-cuda-runtime-cu12==12.8.90", serving)
        self.assertIn("vllm==0.18.1", serving)
        for pin in tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["optional-dependencies"]["train"]:
            self.assertIn(pin, client)
        self.assertTrue(any(line.startswith("en-core-web-sm @ https://github.com/") for line in client))

    def test_host_failure_precedes_download_or_install(self):
        """A missing driver must not trigger package installation or any model download."""
        setup = module("setup_experiment.py")
        with (patch.object(setup, "checkout_commit", return_value="source"),
              patch.object(setup, "host_report", side_effect=ValueError("driver missing")),
              patch.object(subprocess, "run") as run):
            with self.assertRaisesRegex(ValueError, "driver missing"):
                setup.setup(ROOT / "unused", None, False)
            run.assert_not_called()

    def test_checkout_requires_the_project_history_before_host_setup(self):
        """Reject a ZIP inside another checkout, shallow history and a missing corpus parent."""
        setup = module("setup_experiment.py")
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary) / "project"
            subprocess.run(["git", "init", "--quiet", "-b", "main", repo], check=True)
            archive = repo / "unpacked"
            archive.mkdir()
            with patch.object(setup, "ROOT", archive), patch.object(setup, "host_report") as host:
                with self.assertRaisesRegex(ValueError, "--source-zip"):
                    setup.setup(archive / "cache", None, False)
                host.assert_not_called()
            commit = ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                      "-c", "commit.gpgSign=false", "commit", "--quiet", "--allow-empty", "-m", "fixture"]
            subprocess.run(commit, cwd=repo, check=True)
            parent = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            manifest = repo / "data/corpus/english_search_v2/summary.json"
            manifest.parent.mkdir(parents=True)
            setup.write(manifest, {"parent_commit": parent})
            subprocess.run(["git", "add", "data"], cwd=repo, check=True)
            subprocess.run(commit, cwd=repo, check=True)
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            self.assertEqual(setup.checkout_commit(repo), head)
            shallow = Path(temporary) / "shallow"
            subprocess.run(["git", "clone", "--quiet", "--depth", "1", repo.as_uri(), shallow], check=True)
            with self.assertRaisesRegex(ValueError, "git fetch --unshallow"):
                setup.checkout_commit(shallow)
            (repo / "untracked").touch()
            with self.assertRaisesRegex(ValueError, "clean Git checkout"):
                setup.checkout_commit(repo)
            setup.write(manifest, {"parent_commit": "0" * 40})
            with self.assertRaisesRegex(ValueError, "missing the corpus parent commit"):
                setup.checkout_commit(repo)

    def test_setup_publishes_only_after_complete_verified_model_inventory(self):
        """Exercise fresh setup and resume without network, preserving failed attempts.

        An incomplete model report must not unlock research execution. A same-source
        retry can finish installation; a changed source cannot adopt its environments.
        """
        setup = module("setup_experiment.py")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for role in ["client", "serving"]:
                path = root / f"configs/dependencies/{role}.txt"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture==1.0\n")
            profile = {"model": "fixture/model", "revision": "pinned"}
            report = {"status": "complete", "models": []}
            commands = []

            def run(command, **kwargs):
                """Record install subprocesses and supply the model helper's output."""
                commands.append(command)
                self.assertEqual(kwargs["env"]["PIP_CONFIG_FILE"], os.devnull)
                self.assertNotIn("HF_HUB_OFFLINE", kwargs["env"])
                if "--download-models" in command:
                    setup.write(Path(command[command.index("--out") + 1]), report)

            with (patch.object(setup, "ROOT", root), patch.object(setup, "host_report", return_value={"gpu": "fixture"}),
                  patch.object(setup, "model_profiles", return_value=[profile]),
                  patch.object(setup, "checkout_commit", return_value="source"),
                  patch.object(subprocess, "run", side_effect=run)):
                with self.assertRaisesRegex(ValueError, "model download incomplete"):
                    setup.setup(root / "cache", None, False)
                self.assertFalse((root / "outputs/experiment-installation.json").exists())
                report["models"] = [{**profile, "files": [{"path": "weights", "sha256": "fixture"}]}]
                setup.setup(root / "cache", None, True)
                state = setup.read(root / "outputs/experiment-installation.json")
                self.assertFalse(state["gpu_acceptance_complete"])
                self.assertIsNone(state["smoke_references"])
                self.assertEqual(state["model_manifest_sha256"], setup.sha(Path(state["model_manifest"])))
                commands_before_drift = len(commands)
                setup.write(root / "outputs/experiment-setup/setup_lock.json", {"source_commit": "different"})
                with self.assertRaisesRegex(ValueError, "identical source"):
                    setup.setup(root / "cache", None, True)
                self.assertEqual(len(commands), commands_before_drift)
            self.assertTrue(any(str(root / ".venv/bin/python") == command[0] for command in commands))
            self.assertTrue(any(str(root / ".venv-serving/bin/python") == command[0] for command in commands))
            self.assertFalse(any("train-external" in command or "reference-generate" in command or "infer" in command
                                 for command in commands))

    def test_setup_refuses_to_adopt_unmanaged_environment(self):
        """Existing environments remain untouched when there is no matching setup lock."""
        setup = module("setup_experiment.py")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".venv").mkdir()
            with (patch.object(setup, "ROOT", root), patch.object(setup, "sha", return_value="fixture"),
                  patch.object(setup, "host_report", return_value={}),
                  patch.object(setup, "checkout_commit", return_value="source"),
                  patch.object(subprocess, "run") as run):
                with self.assertRaisesRegex(ValueError, "unmanaged environment"):
                    setup.setup(root / "cache", None, False)
                run.assert_not_called()
            self.assertTrue((root / ".venv").is_dir())

    def test_original_smoke_input_identity_available_from_git_only(self):
        """Reproduce the original input IDs without a raw-answer ZIP or new allocation."""
        operator = module("run_experiment.py")
        queries = operator.training_smoke_queries()
        expected = json.loads((ROOT / "results/public/rrd-v8-development-resume-20261104/reference-integrity.json").read_text())
        self.assertEqual([query.query_id for query in queries], expected["accepted_query_ids"])
        self.assertTrue(all(query.split == "train" for query in queries))

    def test_partial_smoke_answers_never_trigger_new_teacher_calls(self):
        """Git-only acceptance must preserve partial generations instead of resampling."""
        operator = module("run_experiment.py")
        with tempfile.TemporaryDirectory() as temporary:
            flow = operator.Workflow.__new__(operator.Workflow)
            flow.base = Path(temporary)
            flow.installation = {"smoke_references": None}
            flow.bank, flow.policy, flow.taxonomy = [ROOT / name for name in ["bank", "policy", "taxonomy"]]
            release = flow.base / "smoke-reference-release"
            release.mkdir()
            (release / "references.jsonl").write_text("partial\n")
            with patch.object(flow, "teacher") as teacher:
                with self.assertRaisesRegex(ValueError, "partial smoke references"):
                    flow.smoke_references()
                teacher.assert_not_called()
            self.assertEqual((release / "references.jsonl").read_text(), "partial\n")

    def test_changed_supplied_smoke_answers_are_rejected(self):
        """External optional references remain bound to the setup-time file hash."""
        operator = module("run_experiment.py")
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "refs.jsonl"
            path.write_text("changed\n")
            flow = operator.Workflow.__new__(operator.Workflow)
            flow.installation = {"smoke_references": str(path), "smoke_references_sha256": "old"}
            with self.assertRaisesRegex(ValueError, "bytes changed"):
                flow.smoke_references()

    def test_serving_environment_is_ignored(self):
        """The connected installer must not expose its serving environment to Git scans."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "--quiet", root], check=True)
            (root / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
            result = subprocess.run(["git", "check-ignore", ".venv-serving/bin/python"], cwd=root, capture_output=True)
            self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
