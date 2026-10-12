"""Check that the teaching files execute honestly through the existing reward contract."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("rrd_file_example", ROOT / "scripts/check_reward_fixture.py")
EXAMPLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXAMPLE)


class RRDFileExampleTests(unittest.TestCase):
    """Exercise documented files while protecting the manual/fixture provenance boundary."""

    def test_documented_reward_arithmetic_and_prompt(self):
        """Verify four distinct error cases, local prompt output, and honest execution flags."""
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            report = EXAMPLE.run_example(out=output)
            rows = {row["candidate_id"]: row for row in report["candidates"]}
            # Python versions can sum these decimal weights with different final-bit rounding.
            for identifier, expected in zip("ABCD", [1.0, 0.6, 0.35, -1.0]):
                self.assertAlmostEqual(rows[identifier]["reward"]["total"], expected, delta=1e-12)
            self.assertEqual(rows["B"]["reward"]["components"]["EXAMPLE-exception"], 0.0)
            self.assertEqual(rows["C"]["reward"]["penalties"], {"over_block": 0.25})
            self.assertFalse(rows["D"]["reward"]["valid"])
            self.assertEqual(rows["D"]["reward"]["components"], {})
            self.assertAlmostEqual(sum(row["advantage"] for row in rows.values()), 0.0)
            self.assertEqual(report["teacher_calls"], 0)
            self.assertEqual(report["gpu_updates"], 0)
            self.assertFalse(report["measured_model_performance"])
            reference = json.loads((output / "mock_reference.json").read_text(encoding="utf-8"))
            self.assertTrue(reference["is_mock"])
            self.assertEqual(reference["attempts"], [])
            prompt = (output / "teacher_reference_prompt.txt").read_text(encoding="utf-8")
            self.assertIn("FROZEN RUBRIC:", prompt)
            for number in range(1, 9):
                self.assertIn(f"RP-BASE-{number:03}", prompt)

    def test_manual_example_cannot_be_relabelled_as_rrd(self):
        """A changed provenance label must fail even when the content hash is recomputed."""
        with tempfile.TemporaryDirectory() as temporary:
            copied = Path(temporary) / "example"
            shutil.copytree(EXAMPLE.EXAMPLE, copied)
            path = copied / "rubric_bank.json"
            bank = json.loads(path.read_text(encoding="utf-8"))
            bank.pop("content_hash")
            bank["rubric_source"] = "rrd"
            path.write_text(json.dumps(bank), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "manual fixture bank"):
                EXAMPLE.run_example(copied)


if __name__ == "__main__":
    unittest.main()
