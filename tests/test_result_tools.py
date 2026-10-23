"""Strata builder and result-figure script: provenance-only strata, registry-only figures."""
import importlib.util
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load(name: str):
    """Import a script module by path."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BuildStrataTest(unittest.TestCase):
    def test_test_strata_match_snapshot_and_frozen_counts_without_gold(self):
        strata = load("build_strata")
        real_open = Path.open
        opened = []

        def guard(self, *args, **kwargs):
            opened.append(str(self))
            return real_open(self, *args, **kwargs)

        with mock.patch.object(Path, "open", guard):
            rows = strata.build("test")
        self.assertTrue(opened, "guard must observe the reads")
        self.assertFalse([p for p in opened if "golden" in p], "strata must never read Gold")
        order = [json.loads(line)["query_id"] for line in (ROOT / "data/queries/test/queries.jsonl").read_text(encoding="utf-8").splitlines() if line]
        self.assertEqual([row["query_id"] for row in rows], order)
        protocol = json.loads((ROOT / "configs/protocol.json").read_text(encoding="utf-8"))
        counts = Counter(row["stratum"] for row in rows)
        self.assertEqual(counts, Counter({"approve": 3000, "violation": 1000, "challenge": 1000}))
        self.assertIn("challenge", json.dumps(protocol))

    def test_identity_mismatch_raises(self):
        strata = load("build_strata")
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "q.jsonl").write_text(json.dumps({"query_id": "a"}) + "\n")
            (tmp / "test.provenance.jsonl").write_text(json.dumps({"query_id": "b", "stratum": "approve"}) + "\n")
            with mock.patch.object(strata, "CORPUS", tmp), mock.patch.dict(strata.QUERIES, {"test": tmp / "q.jsonl"}):
                with self.assertRaises(ValueError):
                    strata.build("test")


class PlotResultsTest(unittest.TestCase):
    def registry(self, root: Path) -> None:
        """Write a minimal synthetic registry with two arms and one RL training log."""
        index = []
        for arm, seed, f1, hours in [("B2-1", 17, 0.60, 2.0), ("B2-1", 29, 0.62, 2.1), ("B4", 17, 0.70, 3.0)]:
            run_dir = f"outputs/{arm}-{seed}"
            record = {"evaluations": {"test": {"headline": {"decision_binary_macro_f1": f1, "under_block_all": 0.1,
                                                            "over_block_all": 0.05}}},
                      "costs": {"training_gpu_hours": hours, "teacher_tokens": None},
                      "training": {"run_dir": run_dir}}
            path = root / f"results/runs/{arm}/m/seed-{seed}/run_record.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(record))
            index.append({"arm": arm, "seed": seed, "model": "Qwen/Qwen3.5-4B", "record": str(path.relative_to(root))})
            if arm == "B4":
                (root / run_dir).mkdir(parents=True)
                (root / run_dir / "training_metrics.jsonl").write_text("".join(
                    json.dumps({"step": s, "zero_advantage_all_attempts_ratio": r}) + "\n" for s, r in [(1, 0.5), (2, 0.25)]))
        (root / "results/index.jsonl").write_text("".join(json.dumps(row) + "\n" for row in index))

    def test_figures_from_registry_and_skips_missing_costs(self):
        plot = load("plot_results")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.registry(root)
            out = root / "fig"
            with mock.patch.object(sys, "argv", ["plot_results.py", "--root", str(root), "--out", str(out)]):
                plot.main()
            report = json.loads((out / "figures.json").read_text(encoding="utf-8"))
            self.assertEqual(sorted(report["written"]), sorted(["method_progression.svg", "gpu_hours.svg",
                                                                "zero_advantage.svg", "under_over_block.svg"]))
            self.assertEqual(report["skipped"], ["teacher_budget"])
            progression = {row["label"]: row for row in report["data"]["method_progression"]}
            self.assertAlmostEqual(progression["B2-1"]["mean"], 0.61)
            self.assertEqual(progression["B4"]["n"], 1)
            self.assertIsNone(progression["B4"]["sd"])
            self.assertEqual(report["data"]["zero_advantage"][0]["effective_gradient_ratio"], [0.5, 0.75])
            self.assertTrue((out / "method_progression.svg").read_text(encoding="utf-8").startswith("<svg"))

    def test_empty_registry_writes_no_figures(self):
        plot = load("plot_results")
        with tempfile.TemporaryDirectory() as tmp:
            figures = plot.build(Path(tmp), "test")
            self.assertTrue(all(image is None for image, _ in figures.values()))


if __name__ == "__main__":
    unittest.main()
