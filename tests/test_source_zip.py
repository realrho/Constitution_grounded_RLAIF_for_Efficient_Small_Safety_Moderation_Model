"""Exercise setup, operator locks and resumes on an actual ZIP without project Git metadata."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from test_connected_setup import module


class ArchiveWorkflowTests(unittest.TestCase):
    """Check the ZIP entry point without package installation, model downloads or a GPU."""

    def test_extracted_setup_resume_and_source_drift(self):
        """Bind setup and every stage to the delivered bytes, allowing generated results."""
        setup, operator = module("setup_experiment.py"), module("run_experiment.py")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp).resolve()
            root = directory / "project-main"
            archive = directory / "delivered.zip"
            files = {"pyproject.toml": "", "scripts/gpu/setup_experiment.py": "# fixture",
                     "configs/protocol.json": "{}", "configs/dependencies/client.txt": "",
                     "configs/dependencies/serving.txt": "",
                     "artifacts/rrd/releases/rrd-v8-description-v1/rubric_bank.json": "{}"}
            with ZipFile(archive, "w") as package:
                for name, payload in files.items():
                    package.writestr(f"project-main/{name}", payload)
            with ZipFile(archive) as package:
                package.extractall(directory)
            self.assertFalse((root / ".git").exists())
            profile = {"model": "fixture", "revision": "fixed"}
            commands = []

            def run(command, **kwargs):
                """Mock external processes only; setup and operator locks use real files."""
                commands.append(command)
                if "--download-models" in command:
                    setup.write(Path(command[-1]), {"status": "complete", "models": [{**profile, "files": ["fixture"]}]})
            with (patch.object(setup, "ROOT", root), patch.object(operator, "ROOT", root),
                  patch.object(setup, "host_report", return_value={"gpu": "fixture"}),
                  patch.object(setup, "model_profiles", return_value=[profile]),
                  patch.object(setup.subprocess, "run", side_effect=run),
                  patch.object(setup.subprocess, "check_output", side_effect=AssertionError("Git accessed"))):
                cache = directory / "cache"
                setup.setup(cache, None, False, archive)
                lock = setup.read(root / "outputs/experiment-setup/setup_lock.json")
                self.assertEqual(lock["source_archive_sha256"], setup.sha(archive))
                self.assertNotIn("source_commit", lock)
                self.assertTrue(any("--verify-release" in cmd and "--verify-families" in cmd for cmd in commands))
                archive.unlink()
                setup.setup(cache, None, True)
                workflow = operator.Workflow("first", False)
                self.assertEqual(setup.read(workflow.base / "operator_lock.json")["source_inventory_sha256"],
                                 lock["source_inventory_sha256"])
                (workflow.base / "result.json").write_text("{}")
                operator.Workflow("first", True)
                source = root / "scripts/gpu/setup_experiment.py"
                source.write_text("# changed")
                with self.assertRaisesRegex(ValueError, "missing or changed"):
                    operator.Workflow("first", True)
                source.unlink()
                with self.assertRaisesRegex(ValueError, "missing or changed"):
                    setup.setup(cache, None, True)
                source.write_text(files["scripts/gpu/setup_experiment.py"])
                injected = root / "scripts/unexpected.py"
                injected.touch()
                with self.assertRaisesRegex(ValueError, "unexpected Python source"):
                    operator.Workflow("first", True)
                injected.unlink()
                inventory = root / setup.INVENTORY
                altered = json.loads(inventory.read_text())
                altered["files"].pop("pyproject.toml")
                setup.write(inventory, altered)
                with self.assertRaisesRegex(ValueError, "differs from the installation lock"):
                    operator.Workflow("first", True)

    def test_archive_rejects_unsafe_member(self):
        """An archive name cannot escape the extracted source directory."""
        setup = module("setup_experiment.py")
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "bad.zip"
            with ZipFile(archive, "w") as package:
                package.writestr("main/../outside", "")
            with self.assertRaisesRegex(ValueError, "unsafe source ZIP member"):
                setup.archive_inventory(archive)
