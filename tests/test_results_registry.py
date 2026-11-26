"""Result registry: per-arm/model/seed records, byte checks and frozen paired comparisons."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from policy_rlaif import campaign
from policy_rlaif.evaluation import binary_decision_f1
from policy_rlaif.evaluation.comparisons import compare
from policy_rlaif.io import read_json, read_jsonl, write_json, write_jsonl
from policy_rlaif.pipeline import file_hash
from policy_rlaif.results_registry import record_dir, record_run, registry_runs, validate_results
from policy_rlaif.schemas import digest
import importlib.util

_spec = importlib.util.spec_from_file_location("campaign_workflow_helpers", Path(__file__).with_name("test_campaign_workflow.py"))
_helpers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_helpers)
MODEL, fake_root, fake_run, fake_scores = _helpers.MODEL, _helpers.fake_root, _helpers.fake_run, _helpers.fake_scores

ROOT_DIR = Path(__file__).resolve().parents[1]
QUERIES = [f"q{i}" for i in range(12)]
TRUTH = ["allow", "block"] * 6


class FakeGold(SimpleNamespace):
    """Minimal GoldRecord stand-in exposing the attributes used by comparisons."""

    def model_dump(self):
        """Return a stable JSON form so the Gold hash is reproducible."""
        return {"id": self.query.query_id, "decision": self.output.decision}


GOLD = [FakeGold(query=SimpleNamespace(query_id=q, family_id=f"f{i // 2}"), output=SimpleNamespace(decision=d))
        for i, (q, d) in enumerate(zip(QUERIES, TRUTH))]
GOLD_HASH = digest([g.model_dump() for g in GOLD])


def predictions(path: Path, decided: list[str], identity: dict) -> list[dict]:
    """Write Student prediction rows with the given decisions."""
    rows = [{"query_id": q, "kind": identity.get("kind", "student"), "parsed": {"decision": d},
             "error": None, "truncated": False, "latency_seconds": 1.0, **identity}
            for q, d in zip(QUERIES, decided)]
    write_jsonl(path, rows)
    return rows


def score(path: Path, split: str, rows: list[dict], identity: dict) -> None:
    """Write a measured score whose metric matches the prediction rows."""
    decided = [row["parsed"]["decision"] for row in rows]
    f1 = binary_decision_f1(TRUTH, decided)
    write_json(path, {"split": split, "measured": True, "evaluation_role": "final" if split == "test" else "development",
                      "kind": "student", "policy_hash": "p" * 64, "gold_hash": GOLD_HASH,
                      "predictions_hash": digest(rows), "profile_hash": "c" * 64, "denominators": {"all": 12},
                      "metrics": {"decision_binary_macro_f1": f1, "decision_accuracy": f1, "invalid_rate": 0.0},
                      "scoring_exclusions": {"query_ids": [], "dropped_prediction_ids": [], "scored_n": 12},
                      **identity})


def trained(root: Path, arm: str, seed: int, decided: list[str]) -> dict:
    """Create run, materialization, selection, test predictions and score for one seed."""
    interval = campaign.load_template(root, arm)["evaluation_interval_steps"]
    run, lock_hash = fake_run(root, arm, seed, 2 * interval, interval)
    lock = read_json(run / "training_lock.json")
    lock["rubric_hash"] = "r" * 64
    lock["references_hash"] = "a" * 64
    write_json(run / "training_lock.json", lock)
    lock_hash = digest(lock)
    for step in (interval, 2 * interval):
        manifest = read_json(run / f"checkpoint-{step}" / "checkpoint_manifest.json")
        manifest["lock_hash"] = lock_hash
        write_json(run / f"checkpoint-{step}" / "checkpoint_manifest.json", manifest)
    completion = read_json(run / "completion.json")
    completion["lock_hash"] = lock_hash
    write_json(run / "completion.json", completion)
    write_jsonl(run / "training_metrics.jsonl", [{"step": s, "gpu_seconds": 3600.0, "forward_tokens": 10,
                                                  "backward_tokens": 10} for s in range(1, 2 * interval + 1)])
    scores = fake_scores(root, run, lock_hash, {interval: 0.5, 2 * interval: 0.6},
                         {interval: 0.0, 2 * interval: 0.0})
    selection = campaign.select_checkpoint(root, arm, seed, run, scores)
    inputs = run.parent / "inputs"
    inputs.mkdir()
    write_json(inputs / "experiment.json", lock["experiment"])
    write_json(inputs / "materialization.json", {"arm": arm, "seed": seed, "experiment_hash": digest(lock["experiment"]),
                                                 "protocol_sha256": campaign.protocol_sha256(root),
                                                 "template_sha256": file_hash(root / "configs/experiments/campaign" / f"{arm}.json"),
                                                 "model_profile_hash": digest(lock["model"]),
                                                 "references_hash": lock["references_hash"],
                                                 "rubric_hash": "r" * 64, "rubric_source": "rrd",
                                                 "files_sha256": {"experiment.json": file_hash(inputs / "experiment.json")}})
    identity = {"model": MODEL["model"], "revision": MODEL["revision"], "adapter_hash": selection["adapter_hash"],
                "training_lock_hash": lock_hash, "rubric_hash": "r" * 64}
    rows = predictions(run.parent / "test_predictions.jsonl", decided, identity)
    score(run.parent / "test_score.json", "test", rows, identity)
    return {"arm": arm, "seed": seed, "scores": {"test": run.parent / "test_score.json"},
            "predictions": {"test": run.parent / "test_predictions.jsonl"}, "run": run, "inputs": inputs,
            "selection_record": campaign.selection_record_path(root, arm, seed)}


class ResultsRegistryTests(unittest.TestCase):
    """Records keep every metric traceable to the selected checkpoint and frozen protocol."""

    def test_record_validate_aggregate_and_compare(self):
        """Register two arms over three seeds, revalidate bytes and run the frozen comparisons."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            perfect = list(TRUTH)
            weak = [d if i % 3 else ("block" if d == "allow" else "allow") for i, d in enumerate(TRUTH)]
            for seed in (17, 29, 43):
                spec = trained(root, "B3", seed, perfect)
                record = record_run(root, **spec)
                self.assertEqual(record["evaluations"]["test"]["headline"]["decision_binary_macro_f1"], 1.0)
                self.assertEqual(record["selection"]["selected_step"], 100)
                self.assertAlmostEqual(record["costs"]["training_gpu_hours"], 100.0)
                record_run(root, **trained(root, "B2-1", seed, weak))
            target = record_dir(root, "B3", MODEL["model"], MODEL["revision"], 17)
            self.assertTrue((target / "metrics/test.json").is_file())
            self.assertTrue((target / "selection_record.json").is_file())
            self.assertEqual(validate_results(root), {"records": 6, "by_arm": {"B3": 3, "B2-1": 3}})
            self.assertEqual(len(read_jsonl(root / "results/index.jsonl")), 6)
            self.assertEqual(sorted(run["seed"] for run in registry_runs(root, "B3")), [17, 29, 43])
            with self.assertRaisesRegex(ValueError, "already exists"):
                record_run(root, "B3", 17, scores={"test": target / "metrics/test.json"},
                           run=root / "x", inputs=root / "x", selection_record=root / "x")
            protocol = json.loads((root / "configs/protocol.json").read_text())
            report = compare(root, GOLD, protocol, iterations=200)
            rows = [row for row in report["comparisons"] if row["comparison"] == "B3_vs_B2-1"]
            self.assertEqual([row["seed"] for row in rows], [17, 29, 43])
            self.assertGreater(rows[0]["difference_b_minus_a"], 0)
            self.assertIn("holm_p_value", rows[0])
            self.assertEqual(report["holm_family_size"], 12)
            self.assertEqual(report["holm_observed_tests"], 3)
            self.assertFalse(report["confirmatory_complete"])
            self.assertIn("B3_vs_B2-2", {row["comparison"] for row in report["missing"]})
            copy = target / "metrics/test.json"
            copy.write_text(copy.read_text().replace('"measured": true', '"measured": true '))
            with self.assertRaisesRegex(ValueError, "metric copy changed"):
                validate_results(root)

    def test_scoped_single_seed_arm_aggregates_and_reports_missing_comparisons(self):
        """campaign_scope seeds define a complete arm; excluded arms stay missing, never estimated."""
        spec_path = ROOT_DIR / "scripts/aggregate_results.py"
        spec = importlib.util.spec_from_file_location("aggregate_results_under_test", spec_path)
        aggregate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(aggregate)
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            self.assertEqual(campaign.campaign_scope(campaign.load_protocol(root))["B4"], [17])
            record_run(root, **trained(root, "B4", 17, list(TRUTH)))
            record_run(root, **trained(root, "B3", 17, list(TRUTH)))
            args = SimpleNamespace(arm="B4", split="test", model=None, protocol=root / "configs/protocol.json",
                                   out=root / "results/summaries/B4-test.json")
            report = aggregate.registry_summary(args)
            self.assertEqual(report["seeds"], [17])
            self.assertIsNone(report["metrics"]["decision_binary_macro_f1"]["sample_sd"])
            # B3 is scoped to three seeds, so one registered seed is still incomplete.
            with self.assertRaisesRegex(ValueError, "registered seeds"):
                aggregate.registry_summary(SimpleNamespace(**{**vars(args), "arm": "B3"}))
            protocol = json.loads((root / "configs/protocol.json").read_text())
            report = compare(root, GOLD, protocol, iterations=50)
            missing = {row["comparison"] for row in report["missing"] if "absent_arms" in row}
            self.assertTrue({"B4_vs_B3p", "B4_vs_B4_no_dynamic_cost_efficiency"} <= missing)
            self.assertEqual(report["holm_family_size"], 12)

    def test_record_rejections(self):
        """Unselected checkpoints, other runs and evaluation-only misuse are refused."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            spec = trained(root, "B3", 17, list(TRUTH))
            result = read_json(spec["scores"]["test"])
            result["adapter_hash"] = "0" * 64
            write_json(spec["scores"]["test"], result)
            with self.assertRaisesRegex(ValueError, "selected checkpoint"):
                record_run(root, **spec)
            with self.assertRaisesRegex(ValueError, "trained arms need"):
                record_run(root, "B3", 17, scores=spec["scores"])
            with self.assertRaisesRegex(ValueError, "evaluation-only"):
                record_run(root, "B5", 17, scores=spec["scores"])
            other = trained(root, "B3", 29, list(TRUTH))
            with self.assertRaisesRegex(ValueError, "different run|does not match"):
                record_run(root, **{**other, "selection_record": spec["selection_record"]})
            self.assertFalse((root / "results/index.jsonl").exists())

    def test_registry_rejects_stale_materialization(self):
        """Materialized protocol, model and reference identities must match the actual run."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            spec = trained(root, "B3", 17, list(TRUTH))
            path = spec["inputs"] / "materialization.json"
            record = read_json(path)
            for field, error in (("protocol_sha256", "another protocol"),
                                 ("model_profile_hash", "training model"),
                                 ("references_hash", "training references")):
                write_json(path, {**record, field: "0" * 64})
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, error):
                    record_run(root, **spec)


if __name__ == "__main__":
    unittest.main()
