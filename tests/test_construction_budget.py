"""Regression guard for the RRD construction prompt budget.

The moderation prompt-budget check does not cover RRD *construction* requests,
which embed the full structured policy, the evaluator catalog, 8 ConstructionSample
examples (reference + two raw rollouts) and a growing ``kept`` list.  The
historical served Teacher context (20,480 with an 8,192 completion allowance)
overflowed even at the floor; these tests keep that diagnosis documented and
assert that the configured ``max_model_len`` in teacher_service.json covers the
synthetic stress request at the ``max_proposals`` kept bound without truncating
policy text.  The pinned tokenizer is loaded from the local HF cache only; these
tests never make a network call or load model weights.
"""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

from policy_rlaif.experiment import load_inputs, load_queries
from policy_rlaif.rrd.construction import (SYSTEM, ConstructionConfig,
                                          ConstructionSample, Proposals,
                                          FilterVerdict)
from policy_rlaif.rrd.catalog import evaluator_catalog

ROOT = Path(__file__).resolve().parents[1]
SERVICE = json.loads((ROOT / "configs/models/teacher_service.json").read_text(encoding="utf-8"))
SERVED_MAX_TOKENS = SERVICE["max_tokens"]
SERVED_MAX_MODEL_LEN = SERVICE.get("max_model_len")
HISTORICAL_MAX_MODEL_LEN = 20480
HISTORICAL_INPUT_HEADROOM = HISTORICAL_MAX_MODEL_LEN - SERVED_MAX_TOKENS


def _load_budget_module():
    path = ROOT / "scripts/check_construction_prompt_budget.py"
    spec = importlib.util.spec_from_file_location("check_construction_prompt_budget", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_construction_prompt_budget"] = module
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(__import__("importlib").util.find_spec("transformers"),
                     "pinned tokenizer integration optional")
class ConstructionPromptBudgetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer
        profile = json.loads((ROOT / "configs/models/teacher.json").read_text(encoding="utf-8"))
        try:
            cls.tokenizer = AutoTokenizer.from_pretrained(
                profile["model"], revision=profile["revision"],
                trust_remote_code=False, local_files_only=True)
        except Exception as skipped:  # pragma: no cover - cache dependent
            raise unittest.SkipTest(f"pinned tokenizer not cached: {skipped}")
        cls.policy, cls.taxonomy = load_inputs(
            ROOT / "constitution/community_guidelines/policy.json",
            ROOT / "constitution/community_guidelines/taxonomy.json")
        cls.queries = load_queries(ROOT / "data/queries/rrd/queries.jsonl")
        cls.module = _load_budget_module()

    def _floor_request(self, stage, n_kept=0, maximal=False):
        """Reproduce construction.py's exact request shape (floor or synthetic stress)."""
        cfg = ConstructionConfig()
        examples = []
        make_reference = self.module.maximal_reference if maximal else self.module.minimal_reference
        for query in self.queries[: cfg.prompt_examples]:
            ref = make_reference(query, self.policy)
            examples.append(ConstructionSample(
                query=query, reference=ref,
                responses=[self.module.rollout(query.text, maximal),
                           self.module.rollout(query.text, maximal)]).model_dump())
        catalog = evaluator_catalog(self.policy, self.taxonomy)
        shared = {
            "policy": self.policy.model_dump(exclude={"raw_text"}),
            "examples": examples,
            "evaluators": {key: {"target": val.target, "semantics": val.description}
                           for key, val in catalog.items()}}
        kept = []
        for i in range(n_kept):
            rec = self.module.proposal_record(i, maximal)
            rec["evaluator_id"] = sorted(catalog)[0]
            kept.append(rec)
        candidate = kept[-1] if kept else self.module.proposal_record(0, maximal) | {
            "evaluator_id": sorted(catalog)[0]}
        if stage in ("propose", "decompose"):
            payload = {"parent": kept[-1] if kept and stage == "decompose" else None,
                       "kept": kept, "max_candidates": cfg.initial_candidates,
                       "required_targets": cfg.required_targets, "instruction": "x"}
            schema = Proposals.model_json_schema()
        elif stage == "alignment":
            payload = {"candidate": candidate, "instruction": "x"}
            schema = FilterVerdict.model_json_schema()
        else:
            payload = {"candidate": candidate, "kept": kept, "instruction": "x"}
            schema = FilterVerdict.model_json_schema()
        return {**shared, "stage": stage, "response_schema": schema, **payload}

    def _tokens(self, request):
        return self.module.measure_request(self.tokenizer, SYSTEM, request)

    def test_historical_context_overflowed_at_floor(self):
        """Documented diagnosis: the historical 20,480 context could not hold construction."""
        self.assertGreater(self._tokens(self._floor_request("propose")), HISTORICAL_INPUT_HEADROOM)
        self.assertGreater(self._tokens(self._floor_request("alignment")), HISTORICAL_MAX_MODEL_LEN)

    def test_configured_context_covers_synthetic_scenario_at_kept_bound(self):
        """Synthetic stress requests at kept=max_proposals fit with the full completion allowance."""
        self.assertIsNotNone(SERVED_MAX_MODEL_LEN, "teacher_service.json must set max_model_len")
        bound = ConstructionConfig().max_proposals
        for stage in ("propose", "decompose", "alignment", "redundancy"):
            request = self._floor_request(stage, bound, maximal=True)
            tokens = self._tokens(request)
            self.assertLessEqual(tokens + SERVED_MAX_TOKENS, SERVED_MAX_MODEL_LEN, stage)
            self.assertLessEqual(self.module.request_chars(SYSTEM, request), SERVICE["max_prompt_chars"], stage)

    def test_policy_text_is_never_truncated(self):
        """Every structured clause reaches the wire byte-identical."""
        request = json.dumps(self._floor_request("propose"), ensure_ascii=False)
        for clause in self.policy.clauses:
            self.assertIn(json.dumps(clause.text, ensure_ascii=False)[1:-1], request)

    def test_kept_growth_is_monotone(self):
        """The echoed kept list only makes the overflow worse."""
        base = self._tokens(self._floor_request("propose", 0))
        grown = self._tokens(self._floor_request("propose", 16))
        self.assertGreater(grown, base)


if __name__ == "__main__":
    unittest.main()
