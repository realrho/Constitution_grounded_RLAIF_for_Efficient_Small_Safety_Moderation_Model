"""Campaign contracts remain explicit proposals, separate from executable smoke profiles."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class CampaignTests(unittest.TestCase):
    """Detect accidental differences in shared-supervision comparison arms."""

    def test_shared_rl_identity_and_penalty_only_contrast(self):
        """All RL arms share B2, references, model revision and prompt budgets."""
        templates=[json.loads(p.read_text()) for p in (ROOT/"configs/experiments/campaign").glob("*.json")]
        self.assertEqual(len(templates),8)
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
            self.assertEqual(row["experiment"]["max_steps"],"TBU")

    def test_budget_step_estimate_uses_observations(self):
        """Unequal pilot token counts require ceiling steps and a bounded overshoot."""
        spec=importlib.util.spec_from_file_location("match_budget",ROOT/"scripts/match_compute_budget.py")
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        unit="logical_sequence_token_passes_excluding_checkpoint_recomputation"
        row=lambda step,n:dict(step=step,budget_unit=unit,forward_tokens=n,backward_tokens=n)
        result=module.match_budget([row(1,50)],[row(1,15),row(2,20)])
        self.assertEqual(result["max_budget_tokens"],100)
        self.assertEqual(result["estimated_max_steps"],3)
