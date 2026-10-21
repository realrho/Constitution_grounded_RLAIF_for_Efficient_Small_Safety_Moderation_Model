"""Frozen campaign templates stay consistent with the protocol and separate from smoke profiles."""
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class CampaignTests(unittest.TestCase):
    """Detect accidental differences in shared-supervision comparison arms."""

    def test_shared_rl_identity_and_penalty_only_contrast(self):
        """All RL arms share B2, references, model revision and prompt budgets."""
        templates=[json.loads(p.read_text()) for p in (ROOT/"configs/experiments/campaign").glob("*.json")]
        self.assertEqual(sorted(row["arm"] for row in templates),["B2-1","B2-2","B3","B3p","B4","B4_no_dynamic"])
        rl=[row for row in templates if row["experiment"]["method"]=="rl"]
        fields=("initialization","model_revision","max_prompt_length","max_completion_length")
        self.assertEqual(len({tuple(row["experiment"][key] for key in fields) for row in rl}),1)
        self.assertEqual({row["experiment"]["initialization"] for row in rl},{"B2"})
        self.assertEqual(len({row["shared_teacher_reference_hash"] for row in rl}),1)
        by_id={row["arm"]:row["experiment"] for row in templates}
        a={k:v for k,v in by_id["B3"].items() if k not in {"name","scalar_penalties"}}
        b={k:v for k,v in by_id["B3p"].items() if k not in {"name","scalar_penalties"}}
        self.assertEqual(a,b)
        self.assertFalse(by_id["B3"]["scalar_penalties"])
        self.assertTrue(by_id["B3p"]["scalar_penalties"])
        for row in templates:
            experiment=row["experiment"]
            self.assertEqual(row["status"],"frozen_executable")
            self.assertEqual(row["training_seeds"],[17,29,43])
            self.assertEqual(row["reward_bank"],"rrd")
            if experiment["method"]=="sft":
                self.assertEqual(experiment["initialization"],"base")
                self.assertEqual((experiment["max_steps"],experiment["learning_rate"]),({"B2-1":2000,"B2-2":4000}[row["arm"]],1e-4))
            else:
                self.assertEqual((experiment["max_steps"],experiment["learning_rate"]),(300,1e-5))

    def test_sft_arms_differ_only_in_name_and_steps(self):
        """B2-2 is the B2-1 recipe with more fixed steps; no compute matching or pilot remains."""
        load=lambda arm:json.loads((ROOT/"configs/experiments/campaign"/f"{arm}.json").read_text())
        one,two=load("B2-1"),load("B2-2")
        strip=lambda row:{k:v for k,v in row["experiment"].items() if k not in {"name","max_steps"}}
        self.assertEqual(strip(one),strip(two))
        self.assertIsNone(two["experiment"]["max_budget_tokens"])
        protocol=json.loads((ROOT/"configs/protocol.json").read_text())
        self.assertEqual({k:protocol["main_experiment_steps"][k] for k in ("B2-1","B2-2")},{"B2-1":2000,"B2-2":4000})
        self.assertNotIn("incremental_compute_budget",protocol)
        self.assertEqual(protocol["comparisons"]["confirmatory"][:2],["B3_vs_B2-1","B3_vs_B2-2"])
        self.assertIn("B2-1/seed-17",protocol["shared_b2_checkpoint"])
