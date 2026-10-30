"""Regression checks for local snapshot launch evidence; no model calls or GPU."""
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("teacher_recorder", ROOT / "scripts/record_teacher_server.py")
RECORDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RECORDER)
PROFILE = json.loads((ROOT / "configs/models/teacher_service.json").read_text(encoding="utf-8"))


class TeacherIdentityEvidenceTest(unittest.TestCase):
    """The original attestation guard must still reject missing or mismatched evidence."""

    def _record(self, *, include_path=True, snapshot_revision=None, launch_revision=None):
        """Run the real recorder against synthetic process/endpoint evidence.

        Args: include_path controls loader evidence; revision overrides exercise
            the two identity guards. Returns the parsed attestation on success.
        Raises the recorder's ValueError on invalid evidence. No real process or
            network endpoint is accessed.
        """
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        snapshot = root / (snapshot_revision or PROFILE["revision"])
        snapshot.mkdir()
        for name in ("config.json", "model.safetensors.index.json"):
            (snapshot / name).write_text("{}\n", encoding="utf-8")
        profile = {**PROFILE, "base_url": "http://127.0.0.1:8000/v1"}
        (root / "profile.json").write_text(json.dumps(profile), encoding="utf-8")
        (root / "process.json").write_text('{"pid": 4242}', encoding="utf-8")
        log = [PROFILE["revision"], "dtype=torch.bfloat16", "quantization=fp8", "kv_cache_dtype=auto",
               "Fp8OnlineLinearMethod", "Application startup complete", "v" + PROFILE["vllm_version"]]
        if include_path:
            log.append(str(snapshot.resolve()))
        (root / "startup.log").write_text("\n".join(log), encoding="utf-8")
        command = ["vllm", "serve", str(snapshot.resolve()), "--revision", launch_revision or PROFILE["revision"],
                   "--quantization", "fp8", "--dtype", "bfloat16", "--kv-cache-dtype", "auto",
                   "--max-model-len", str(PROFILE["max_model_len"])]
        real_read_bytes, real_read_text = Path.read_bytes, Path.read_text

        def read_bytes(path):
            """Substitute only the synthetic process command; read fixture bytes normally."""
            if path == Path("/proc/4242/cmdline"):
                return ("\0".join(command) + "\0").encode()
            return real_read_bytes(path)

        def read_text(path, *args, **kwargs):
            """Substitute only the synthetic process start identity; preserve fixture reads."""
            if path == Path("/proc/4242/stat"):
                return "4242 (vllm) " + " ".join(["0"] * 19 + ["12345"])
            return real_read_text(path, *args, **kwargs)

        output = root / "identity.json"
        arguments = ["record_teacher_server.py", "--profile", str(root / "profile.json"),
                     "--process", str(root / "process.json"), "--log", str(root / "startup.log"),
                     "--snapshot", str(snapshot), "--out", str(output)]
        response = io.BytesIO(json.dumps({"data": [{"id": PROFILE["model"]}]}).encode())
        with patch.object(sys, "argv", arguments), patch.object(RECORDER.os, "kill"), \
                patch.object(Path, "read_bytes", read_bytes), patch.object(Path, "read_text", read_text), \
                patch.object(RECORDER, "urlopen", return_value=response) as endpoint, \
                patch.dict(os.environ, {"MODEL_API_KEY": ""}), patch("sys.stdout", new_callable=io.StringIO):
            try:
                RECORDER.main()
            except ValueError:
                self.assertFalse(output.exists())
                endpoint.assert_not_called()
                raise
        return json.loads(output.read_text(encoding="utf-8"))

    def test_matching_snapshot_is_attested(self):
        """A matching path, revision, live command and endpoint produce bound evidence."""
        result = self._record()
        self.assertEqual(result["model"], PROFILE["model"])
        self.assertEqual(result["revision"], PROFILE["revision"])
        self.assertEqual(Path(result["snapshot"]).name, PROFILE["revision"])
        self.assertEqual(set(result["identity_files_sha256"]), {"config.json", "model.safetensors.index.json"})

    def test_missing_snapshot_log_still_refuses(self):
        """Reproduce the failed A run without weakening the existing evidence requirement."""
        with self.assertRaisesRegex(ValueError, "loaded snapshot differs"):
            self._record(include_path=False)

    def test_wrong_snapshot_revision_still_refuses(self):
        """A logged local directory cannot substitute for the pinned revision."""
        with self.assertRaisesRegex(ValueError, "loaded snapshot differs"):
            self._record(snapshot_revision="0" * 40)

    def test_wrong_live_revision_still_refuses(self):
        """A valid cache cannot compensate for a different live process revision."""
        with self.assertRaisesRegex(ValueError, "launch option: --revision"):
            self._record(launch_revision="0" * 40)


@unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "Linux launcher and symlink contract")
class TeacherLauncherTest(unittest.TestCase):
    """Exercise snapshot selection, launch arguments and readiness together without a GPU."""

    def _launch(self, missing=False):
        """Capture the real launch and readiness arguments through a symlinked cache.

        Args: missing omits config.json to exercise early refusal. Returns the
            subprocess result, launch/readiness arguments and canonical snapshot path.
        No server is launched; setsid, the Python entrypoints and sleep are inert.
        """
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        cache = root / "real-cache"
        snapshot = cache / "hub" / ("models--" + PROFILE["model"].replace("/", "--")) / "snapshots" / PROFILE["revision"]
        snapshot.mkdir(parents=True)
        if not missing:
            (snapshot / "config.json").write_text("{}", encoding="utf-8")
        alias = root / "cache-alias"
        alias.symlink_to(cache, target_is_directory=True)
        source = (ROOT / "scripts/gpu/run_pilot.sh").read_text(encoding="utf-8")
        selection = source[source.index('TEACHER_SNAPSHOT="$HF_HOME'):source.index('\nRUN="$ROOT/outputs/')]
        functions = source[source.index("start_server() {"):source.index("\nsupersede_identity() {")]
        harness = "set -euo pipefail\n" + selection + "\n" + functions + "\n" + '''
setsid() { printf '%s\\0' "$@" > "$CAPTURE"; }
record_probe() {
  if [[ "$1" == scripts/gpu/wait_for_server.py ]]; then
    printf '%s\\0' "$@" > "$READY_CAPTURE"
  fi
}
log() { :; }
sleep() { :; }
PY=record_probe
start_teacher teacher-prepare unused-identity unused-profile
wait
'''
        capture = root / "argv.bin"
        ready_capture = root / "ready.bin"
        (root / "logs").mkdir()
        env = {**os.environ, "PY": sys.executable, "HF_HOME": str(alias), "TEACHER_MODEL": PROFILE["model"],
               "TEACHER_REVISION": PROFILE["revision"], "TEACHER_MAX_MODEL_LEN": str(PROFILE["max_model_len"]),
               "TEACHER_PORT": "8000", "RUN": str(root), "TEACHER_SNAPSHOT": "", "CAPTURE": str(capture),
               "READY_CAPTURE": str(ready_capture), "VLLM": "inert-vllm", "VLLM_VENV": str(root),
               "GPU_MEMORY_UTILIZATION": "0.92"}
        result = subprocess.run(["bash", "-s"], input=harness, env=env, capture_output=True, text=True)
        arguments = capture.read_bytes().decode().split("\0")[:-1] if capture.exists() else []
        readiness = ready_capture.read_bytes().decode().split("\0")[:-1] if ready_capture.exists() else []
        return result, arguments, readiness, snapshot

    def test_canonical_snapshot_keeps_served_identity_and_teacher_flags(self):
        """The path comes from the pinned snapshot while public identity and science stay fixed."""
        result, arguments, readiness, snapshot = self._launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(arguments[:4], ["nohup", "inert-vllm", "serve", str(snapshot.resolve())])
        self.assertEqual(arguments[4:], [
            "--revision", PROFILE["revision"], "--tokenizer-revision", PROFILE["revision"],
            "--dtype", "bfloat16", "--served-model-name", PROFILE["model"], "--tokenizer", PROFILE["model"],
            "--quantization", "fp8", "--kv-cache-dtype", "auto", "--max-num-seqs", "4",
            "--max-num-batched-tokens", "8192", "--gdn-prefill-backend", "triton", "--max-model-len", "131072",
            "--gpu-memory-utilization", "0.92", "--language-model-only", "--no-enable-prefix-caching",
            "--enforce-eager", "--host", "127.0.0.1", "--port", "8000",
        ])
        self.assertEqual(readiness[0], "scripts/gpu/wait_for_server.py")
        ready_options = dict(zip(readiness[1::2], readiness[2::2]))
        self.assertEqual(ready_options["--model"], PROFILE["model"])
        self.assertEqual(ready_options["--base-url"], "http://127.0.0.1:8000/v1")

    def test_missing_snapshot_refuses_before_launch(self):
        """An absent snapshot must not reach the server probe."""
        result, arguments, readiness, _ = self._launch(missing=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(arguments, [])
        self.assertEqual(readiness, [])
        self.assertIn("missing Teacher snapshot", result.stderr)
