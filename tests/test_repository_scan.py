"""Keep documentation checks outside the sealed answer-release boundary."""
from html import unescape
import importlib.util
from pathlib import Path
import re
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


class RepositoryScanTests(unittest.TestCase):
    """Verify that general text scans never open human answer releases."""

    def test_recipient_guide_installs_from_the_delivered_zip(self):
        """Reject clone/login instructions and setup examples that omit the supplied ZIP."""
        guide = (ROOT / "docs/h100_experiment_guide_ko.html").read_text(encoding="utf-8")
        commands = [unescape(block) for block in re.findall(r"<pre><code>(.*?)</code></pre>", guide, re.S)]
        setup_lines = [line for block in commands for line in block.splitlines()
                       if "bash scripts/gpu/setup_experiment.sh" in line]
        self.assertTrue(setup_lines, "The recipient needs a copyable setup command")
        for line in setup_lines:
            self.assertIn('--source-zip "$HOME/rlaif-main.zip"', line)
        self.assertNotRegex(unescape(guide), r"(?i)\b(?:git\s+clone|gh\s+(?:auth\s+login|repo\s+clone))\b")

    def test_documentation_scan_does_not_read_gold_answers(self):
        """Run the real scanner with answer reads forbidden, including the final test.

        The patched reader raises AssertionError on a Gold-label read; all other
        reads retain their normal behavior, so documentation/config checks still run.
        """
        spec = importlib.util.spec_from_file_location("repository_check", ROOT / "scripts/check_repository.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        original_read_text = Path.read_text

        def guarded_read_text(path, *args, **kwargs):
            """Return ordinary text, raising AssertionError for any Gold answer file."""
            if path.name == "labels.jsonl" and (ROOT / "data/golden") in path.parents:
                raise AssertionError("Documentation scan must not read Gold answers")
            return original_read_text(path, *args, **kwargs)

        with patch.object(Path, "read_text", guarded_read_text):
            report = module.inspect(ROOT)
        self.assertEqual(report["errors"], [])
        self.assertGreater(report["local_links_checked"], 0)
        self.assertGreater(report["configurations_checked"], 0)

    def test_operator_html_checks_local_fragments(self):
        """Reject a broken guide anchor without opening answer releases or changing files."""
        spec = importlib.util.spec_from_file_location("repository_html_check", ROOT / "scripts/check_repository.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        original_read_text = Path.read_text

        def with_broken_anchor(path, *args, **kwargs):
            """Inject a missing fragment into the guide while retaining its real content."""
            text = original_read_text(path, *args, **kwargs)
            if path.name == "h100_experiment_guide_ko.html":
                text += '<a href="#missing-regression-anchor">Broken</a>'
            return text

        with patch.object(Path, "read_text", with_broken_anchor):
            report = module.inspect(ROOT)
        self.assertEqual(report["errors"], [
            "docs/h100_experiment_guide_ko.html: missing anchor: #missing-regression-anchor"
        ])
