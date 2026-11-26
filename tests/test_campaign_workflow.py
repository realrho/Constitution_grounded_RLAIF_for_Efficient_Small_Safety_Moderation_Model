"""Rule-bound checkpoint selection, final-profile binding and campaign ordering."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from policy_rlaif import campaign
from policy_rlaif.io import write_json
from policy_rlaif.schemas import ExperimentConfig, digest
from policy_rlaif.training.checkpoints import artifact_hashes

ROOT = Path(__file__).resolve().parents[1]
MODEL = {"model": "Qwen/Qwen3.5-4B", "revision": "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"}


def fake_root(directory: Path) -> Path:
    """Copy the frozen protocol and campaign templates into an isolated repository root."""
    (directory / "configs/experiments").mkdir(parents=True)
    shutil.copyfile(ROOT / "configs/protocol.json", directory / "configs/protocol.json")
    shutil.copytree(ROOT / "configs/experiments/campaign", directory / "configs/experiments/campaign")
    protocol = json.loads((directory / "configs/protocol.json").read_text())
    for path in (directory / "configs/experiments/campaign").glob("*.json"):
        template = json.loads(path.read_text())
        steps = template["evaluation_interval_steps"] * 2
        template["experiment"]["max_steps"] = steps
        protocol["main_experiment_steps"][template["arm"]] = steps
        write_json(path, template)
    write_json(directory / "configs/protocol.json", protocol)
    return directory


def fake_run(root: Path, arm: str, seed: int, steps: int, interval: int) -> tuple[Path, str]:
    """Create a finished run with content-verified checkpoints on the evaluation grid."""
    run = root / "outputs/campaign" / arm / f"seed-{seed}" / "run"
    run.mkdir(parents=True)
    template_path = root / "configs/experiments/campaign" / f"{arm}.json"
    template = json.loads(template_path.read_text())
    template["experiment"]["max_steps"] = steps
    write_json(template_path, template)
    protocol = json.loads((root / "configs/protocol.json").read_text())
    protocol["main_experiment_steps"][arm] = steps
    write_json(root / "configs/protocol.json", protocol)
    experiment = ExperimentConfig.model_validate({**template["experiment"], "seed": seed}).model_dump()
    lock = {"experiment": experiment, "model": dict(MODEL)}
    write_json(run / "training_lock.json", lock)
    lock_hash = digest(lock)
    for step in campaign.candidate_steps(steps, interval):
        checkpoint = run / f"checkpoint-{step}"
        checkpoint.mkdir()
        (checkpoint / "adapter_model.safetensors").write_bytes(f"weights-{step}".encode())
        (checkpoint / "optimizer_rng.pt").write_bytes(b"state")
        write_json(checkpoint / "update_metrics.json", {"step": step})
        write_json(checkpoint / "checkpoint_manifest.json", {"status": "complete", "step": step, "lock_hash": lock_hash,
                                                              "files_sha256": artifact_hashes(checkpoint)})
    write_json(run / "completion.json", {"status": "training_finished", "steps": steps, "lock_hash": lock_hash})
    return run, lock_hash


def fake_scores(root: Path, run: Path, lock_hash: str, f1: dict[int, float], invalid: dict[int, float]) -> dict:
    """Write measured validation score files bound to each checkpoint."""
    scores = {}
    for step, value in f1.items():
        path = root / "outputs/scores" / run.parent.name / f"step-{step}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, {"split": "validation", "evaluation_role": "development", "measured": True,
                          "adapter_hash": digest(artifact_hashes(run / f"checkpoint-{step}")),
                          "training_lock_hash": lock_hash, "model": MODEL["model"], "revision": MODEL["revision"],
                          "gold_hash": "a" * 64, "metrics": {"decision_binary_macro_f1": value,
                                                             "invalid_rate": invalid[step], "decision_accuracy": value}})
        scores[step] = path
    return scores


class CampaignWorkflowTests(unittest.TestCase):
    """The frozen selection rule needs no human choice and records every candidate."""

    def test_grid_and_tie_break(self):
        """Grid always includes the final update; ties prefer lower invalid rate, then earlier step."""
        self.assertEqual(campaign.candidate_steps(120, 50), [50, 100, 120])
        self.assertEqual(campaign.candidate_steps(100, 50), [50, 100])
        rows = [{"step": 50, "decision_binary_macro_f1": 0.7, "invalid_rate": 0.1},
                {"step": 100, "decision_binary_macro_f1": 0.7 + 1e-13, "invalid_rate": 0.05},
                {"step": 150, "decision_binary_macro_f1": 0.7, "invalid_rate": 0.05},
                {"step": 200, "decision_binary_macro_f1": 0.6, "invalid_rate": 0.0}]
        self.assertEqual(campaign.choose(rows)["step"], 100)
        rows[1]["decision_binary_macro_f1"] = 0.71
        self.assertEqual(campaign.choose(rows)["step"], 100)

    def test_selection_rejects_shortened_or_modified_recipe(self):
        """A smoke run cannot be published as a completed frozen campaign arm."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            run, lock_hash = fake_run(root, "B3", 17, 100, 50)
            scores = fake_scores(root, run, lock_hash, {50: 0.6, 100: 0.7}, {50: 0.0, 100: 0.0})
            completion = json.loads((run / "completion.json").read_text())
            completion["steps"] = 50
            write_json(run / "completion.json", completion)
            with self.assertRaisesRegex(ValueError, "every step"):
                campaign.select_checkpoint(root, "B3", 17, run, scores)
            lock = json.loads((run / "training_lock.json").read_text())
            lock["experiment"]["learning_rate"] *= 2
            write_json(run / "training_lock.json", lock)
            with self.assertRaisesRegex(ValueError, "frozen campaign template"):
                campaign.select_checkpoint(root, "B3", 17, run, scores)
    def test_select_checkpoint_and_profile_binding(self):
        """A selection record is written once and binds final-test profiles to its checkpoint."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            run, lock_hash = fake_run(root, "B3", 17, 120, 50)
            scores = fake_scores(root, run, lock_hash, {50: 0.6, 100: 0.7, 120: 0.7}, {50: 0.0, 100: 0.1, 120: 0.1})
            record = campaign.select_checkpoint(root, "B3", 17, run, scores)
            self.assertEqual(record["selected_step"], 100)
            self.assertEqual(record["evaluation_grid"], [50, 100, 120])
            self.assertEqual(len(record["candidates"]), 3)
            path = campaign.selection_record_path(root, "B3", 17)
            self.assertTrue(path.is_file())
            with self.assertRaisesRegex(ValueError, "already exists"):
                campaign.select_checkpoint(root, "B3", 17, run, scores)
            verified = campaign.verify_selection_record(root, path, adapter_path=run / "checkpoint-100")
            self.assertEqual(verified["adapter_hash"], record["adapter_hash"])
            with self.assertRaisesRegex(ValueError, "not the checkpoint"):
                campaign.verify_selection_record(root, path, adapter_path=run / "checkpoint-50")
            with self.assertRaisesRegex(ValueError, "selection record"):
                campaign.checkpoint_profile(root, run / "checkpoint-50", root / "p.json", selection_record=path)
            (run / "checkpoint-100" / "adapter_model.safetensors").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                campaign.verify_selection_record(root, path)

    def test_selection_rejections(self):
        """Missing grid points, test scores, other runs and changed protocols are rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            run, lock_hash = fake_run(root, "B3", 29, 100, 50)
            scores = fake_scores(root, run, lock_hash, {50: 0.6, 100: 0.7}, {50: 0.0, 100: 0.0})
            with self.assertRaisesRegex(ValueError, "evaluation grid"):
                campaign.select_checkpoint(root, "B3", 29, run, {50: scores[50]}, out=root / "a.json")
            with self.assertRaisesRegex(ValueError, "does not match"):
                campaign.select_checkpoint(root, "B4", 29, run, scores, out=root / "b.json")
            with self.assertRaisesRegex(ValueError, "frozen training seeds"):
                campaign.select_checkpoint(root, "B3", 5, run, scores, out=root / "c.json")
            test_score = json.loads(scores[50].read_text())
            test_score["split"] = "test"
            write_json(scores[50], test_score)
            with self.assertRaisesRegex(ValueError, "validation scores only"):
                campaign.select_checkpoint(root, "B3", 29, run, scores, out=root / "d.json")
            unfinished, _ = fake_run(root, "B3", 43, 100, 50)
            (unfinished / "completion.json").unlink()
            with self.assertRaisesRegex(ValueError, "not finished"):
                campaign.select_checkpoint(root, "B3", 43, unfinished, scores, out=root / "e.json")
            test_score["split"] = "validation"
            write_json(scores[50], test_score)
            record = campaign.select_checkpoint(root, "B3", 29, run, scores, out=root / "f.json")
            self.assertEqual(record["selected_step"], 100)
            protocol = json.loads((root / "configs/protocol.json").read_text())
            protocol["note_for_test"] = "changed"
            (root / "configs/protocol.json").write_text(json.dumps(protocol))
            with self.assertRaisesRegex(ValueError, "different protocol"):
                campaign.verify_selection_record(root, root / "f.json")

    def test_plan_order_and_materialize_preconditions(self):
        """B2-1 selection precedes all B2-initialized arms; materialization refuses missing inputs."""
        plan = campaign.campaign_plan(ROOT)
        order = [(row["arm"], row["seed"]) for row in plan]
        self.assertEqual(order[:3], [("B2-1", 17), ("B2-1", 29), ("B2-1", 43)])
        # amendment-2026-11-10-schedule-reduction: protocol.campaign_scope selects 8 of 18 runs.
        self.assertEqual(order, [("B2-1", 17), ("B2-1", 29), ("B2-1", 43), ("B2-2", 17),
                                 ("B3", 17), ("B3", 29), ("B3", 43), ("B4", 17)])
        steps = {row["arm"]: row["max_steps"] for row in plan}
        self.assertEqual((steps["B2-1"], steps["B2-2"], steps["B3"], steps["B4"]), (2000, 4000, 300, 300))
        self.assertEqual({row["arm"] for row in plan if row["requires"]}, {"B3", "B4"})
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            manifest = root / "reference_manifest.json"
            write_json(manifest, {"policy_hash": "0" * 64})
            with self.assertRaisesRegex(ValueError, "rubric_hash"):
                campaign.materialize(root, "B3", 17, root / "out", references_manifest=manifest)
            with self.assertRaisesRegex(ValueError, "no campaign template"):
                campaign.materialize(root, "C1", 17, root / "out", references_manifest=manifest)


class CampaignScopeTests(unittest.TestCase):
    """protocol.campaign_scope only drops runs; it never changes seeds, steps or order."""

    def write_scope(self, root: Path, scope) -> None:
        """Replace or remove campaign_scope in the isolated protocol copy."""
        protocol = json.loads((root / "configs/protocol.json").read_text())
        protocol.pop("campaign_scope", None)
        if scope is not None:
            protocol["campaign_scope"] = scope
        write_json(root / "configs/protocol.json", protocol)

    def test_without_scope_all_eighteen_runs_are_planned(self):
        """Removing campaign_scope restores every arm at every frozen training seed."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            self.write_scope(root, None)
            plan = campaign.campaign_plan(root)
            self.assertEqual(len(plan), 3 * 6)
            self.assertEqual([row["arm"] for row in plan[::3]], ["B2-1", "B2-2", "B3", "B3p", "B4", "B4_no_dynamic"])
            protocol = campaign.load_protocol(root)
            self.assertIsNone(campaign.campaign_scope(protocol))
            self.assertEqual(campaign.arm_seeds(protocol, "B3p"), [17, 29, 43])

    def test_scope_filters_in_protocol_order_and_reports_arm_seeds(self):
        """Scoped seeds follow training_seeds order; omitted arms have no seeds."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            self.write_scope(root, {"B4": [43, 17], "B2-1": [17]})
            plan = campaign.campaign_plan(root)
            self.assertEqual([(row["arm"], row["seed"]) for row in plan], [("B2-1", 17), ("B4", 17), ("B4", 43)])
            self.assertEqual(plan[1]["selection_record"], "results/selection/B4/seed-17/selection_record.json")
            protocol = campaign.load_protocol(root)
            self.assertEqual(campaign.arm_seeds(protocol, "B4"), [17, 43])
            self.assertEqual(campaign.arm_seeds(protocol, "B3p"), [])
            self.assertEqual(protocol["training_seeds"], [17, 29, 43])

    def test_invalid_scopes_are_rejected(self):
        """The shared B2-1 seed-17 run, known arms and frozen seeds are required."""
        cases = [({"B3": [17]}, "B2-1 seed 17"), ({"B2-1": [29], "B4": [17]}, "B2-1 seed 17"),
                 ({"B2-1": [17], "C1": [17]}, "unknown campaign arm"), ({"B2-1": [17, 5]}, "training_seeds"),
                 ({"B2-1": []}, "training_seeds"), ({"B2-1": [17, 17]}, "training_seeds"),
                 ({"B2-1": ["17"]}, "training_seeds"), ({}, "map campaign arms"), ([17], "map campaign arms")]
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            for scope, error in cases:
                with self.subTest(scope=scope):
                    self.write_scope(root, scope)
                    with self.assertRaisesRegex(ValueError, error):
                        campaign.campaign_plan(root)
            self.write_scope(root, {"B2-2": [17]})
            self.assertEqual([(row["arm"], row["seed"]) for row in campaign.campaign_plan(root)], [("B2-2", 17)])

    def test_checkpoint_profile_carries_batched_execution_fields(self):
        """Evaluation profiles copy inference_batch_size from the training lock's model profile."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fake_root(Path(tmp))
            run, _ = fake_run(root, "B3", 17, 100, 50)
            lock = json.loads((run / "training_lock.json").read_text())
            student = json.loads((ROOT / "configs/models/student_b2.json").read_text())
            lock["model"] = {**student, **MODEL}
            write_json(run / "training_lock.json", lock)
            lock_hash = digest(lock)
            for path in run.glob("checkpoint-*/checkpoint_manifest.json"):
                write_json(path, {**json.loads(path.read_text()), "lock_hash": lock_hash})
            campaign.checkpoint_profile(root, run / "checkpoint-50", root / "profile.json")
            profile = json.loads((root / "profile.json").read_text())
            self.assertEqual((profile["inference_batch_size"], profile["quantization"]), (8, "none"))
            self.assertTrue(profile["adapter_path"].endswith("checkpoint-50"))

    def test_repository_scope_keeps_the_frozen_recipe(self):
        """The amended protocol keeps seeds, steps and templates; only the run list shrinks."""
        protocol = campaign.load_protocol(ROOT)
        self.assertEqual(protocol["training_seeds"], [17, 29, 43])
        self.assertEqual(campaign.campaign_scope(protocol),
                         {"B2-1": [17, 29, 43], "B2-2": [17], "B3": [17, 29, 43], "B4": [17]})
        amendment = next(row for row in protocol["amendments"] if row["id"] == "amendment-2026-11-10-schedule-reduction")
        self.assertIn("pending research owner decision", amendment["approval"])
        for arm in campaign.SFT_ARMS + campaign.RL_ARMS:
            campaign.load_template(ROOT, arm)


if __name__ == "__main__":
    unittest.main()
