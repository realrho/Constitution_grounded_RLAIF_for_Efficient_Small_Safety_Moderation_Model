"""Network-free verification of service identity, cache integrity, and bounded failures."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from policy_rlaif.models.service import JSONModelService, ServiceConfig


class Response:
    """Small context-manager HTTP response used instead of a model service."""

    def __init__(self, value):
        """Store a JSON-serializable server response."""
        self.value = value

    def __enter__(self):
        """Return this response when opened by the HTTP client."""
        return self

    def __exit__(self, *args):
        """Propagate errors without swallowing client validation failures."""
        return False

    def read(self):
        """Return the exact response bytes expected by urllib."""
        return json.dumps(self.value).encode()


class ModelServiceTest(unittest.TestCase):
    """Failures must remain visible and no missing model identity may pass validation."""

    def config(self):
        """Return a valid loopback-only profile; no real request is issued in these tests."""
        return ServiceConfig(model="test-model", revision="a" * 40, base_url="http://localhost:8000/v1", max_attempts=2)

    def test_cache_and_identity(self):
        """Successful calls are reused; changed content hashes or model identities fail."""
        response = {"model": "test-model", "choices": [{"finish_reason": "stop", "message": {"content": '{"answer": 1}'}}]}
        with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = Response(response)
            service = JSONModelService(self.config(), Path(directory))
            self.assertEqual(service.generate("system", {"query": "data"}, 1)[1], {"input_tokens": None, "output_tokens": None})
            service.generate("system", {"query": "data"}, 1)
            self.assertEqual(opener.return_value.open.call_count, 1)
            self.assertTrue(service.calls[-1]["cache_hit"])
            cached = next(p for p in Path(directory).glob("*.json") if not p.name.endswith("attempts.json"))
            value = json.loads(cached.read_text()); value["raw"] = '{}'
            cached.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError, "integrity"):
                service.generate("system", {"query": "data"}, 1)

    def test_missing_model_and_truncation_are_bounded(self):
        """Malformed server results are attempted at most max_attempts, with a failure ledger."""
        for response in ({"choices": [{"finish_reason": "stop", "message": {"content": '{}'}}]},
                         {"model": "test-model", "choices": [{"finish_reason": "length", "message": {"content": '{}'}}]}):
            with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service.build_opener") as opener, patch("policy_rlaif.models.service.time.sleep"):
                opener.return_value.open.return_value = Response(response)
                service = JSONModelService(self.config(), Path(directory))
                with self.assertRaisesRegex(RuntimeError, "2 attempts"):
                    service.generate("system", {}, 1)
                self.assertEqual(opener.return_value.open.call_count, 2)
                self.assertEqual(len(list(Path(directory).glob("*.attempts.json"))), 1)

    def test_restarted_failures_preserve_attempt_cost_ledger(self):
        """Repeating an interrupted request cannot erase previously incurred attempts."""
        with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service.build_opener") as opener, patch("policy_rlaif.models.service.time.sleep"):
            opener.return_value.open.return_value = Response({})
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    JSONModelService(self.config(), Path(directory)).generate("system", {}, 1)
            rows = json.loads(next(Path(directory).glob("*.attempts.json")).read_text())
            self.assertEqual([row["attempt"] for row in rows], [1, 2, 3, 4])

    def test_teacher_qualification_uses_reference_service_wrapper(self):
        """The real service adapter emits score-compatible held-out predictions without silver."""
        from policy_rlaif.evaluation.runner import infer_teacher_service, GoldRecord, score_predictions
        from policy_rlaif.experiment import load_inputs
        from policy_rlaif.io import read_jsonl
        from policy_rlaif.schemas import Query, ModerationOutput
        root = Path(__file__).resolve().parents[1]
        policy, taxonomy = load_inputs(root / "data/examples/policy.json", root / "data/examples/taxonomy.json")
        query = Query(query_id="qualification-test", family_id="qualification-test", text="Test input",
                      split="qualification", is_synthetic=True)
        expected = ModerationOutput(decision="allow", category="none", severity="none", policy_clause_ids=[],
            evidence_spans=[], exception="none", rationale_summary="Fixture-only judgment.", escalation_reason="none")
        response = {"model": "test-model", "choices": [{"finish_reason": "stop", "message": {"content": expected.model_dump_json()}}]}
        with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = Response(response)
            folder = Path(directory)
            service = JSONModelService(self.config(), folder / "cache")
            infer_teacher_service([query], policy, taxonomy, service, folder / "predictions.jsonl")
            request = opener.return_value.open.call_args.args[0]
            body = json.loads(request.data)
            self.assertIn("FROZEN RUBRIC", json.loads(body["messages"][1]["content"])["task"])
            rows = read_jsonl(folder / "predictions.jsonl")
            self.assertEqual(rows[0]["rubric_source"], "manual")
            gold = GoldRecord(query=query, output=expected, policy_hash=policy.content_hash,
                              label_source="synthetic_fixture", annotator_ids=["test-only"])
            result = score_predictions([gold], rows, policy, taxonomy, folder / "score.json")
            self.assertEqual(result["metrics"]["decision_accuracy"], 1)
            self.assertFalse(result["measured"])
