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

    def test_served_context_length_is_optional_capacity(self):
        """Unset max_model_len leaves historical hashes intact; set values must exceed max_tokens."""
        base = self.config()
        self.assertNotIn("max_model_len", base.model_dump())
        served = base.model_copy(update={"max_model_len": 131072})
        self.assertEqual(served.model_dump()["max_model_len"], 131072)
        served.validate_ready()
        with self.assertRaises(ValueError):
            ServiceConfig(model="test-model", revision="a" * 40, base_url="http://localhost:8000/v1",
                          max_tokens=8192, max_model_len=8192).validate_ready()
        profile = json.loads((Path(__file__).resolve().parents[1] / "configs/models/teacher_service.json").read_text())
        self.assertGreater(profile["max_model_len"], profile["max_tokens"])

    def test_actual_context_overflow_stops_before_network(self):
        """Raw rollout lengths cannot bypass the context guard through a synthetic estimate."""
        config = self.config().model_copy(update={"max_model_len": 4096})
        with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service._service_tokenizer") as factory, \
                patch("policy_rlaif.models.service.build_opener") as opener:
            factory.return_value.apply_chat_template.return_value = list(range(2049))
            service = JSONModelService(config, Path(directory))
            with self.assertRaisesRegex(ValueError, "actual request needs"):
                service.generate("unchanged policy", {"rollout": "unbounded raw text"}, 17)
            opener.assert_not_called()
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_context_boundary_uses_exact_outbound_messages(self):
        """Completion allowance is inclusive, with the same chat template flags as serving."""
        from policy_rlaif.models.service import check_service_context
        config = self.config().model_copy(update={"max_model_len": 4096})
        messages = [{"role": "user", "content": "unchanged query"}]
        with patch("policy_rlaif.models.service._service_tokenizer") as factory:
            factory.return_value.apply_chat_template.return_value = [0] * 2048
            self.assertEqual(check_service_context(config, messages), 2048)
            factory.assert_called_once_with(config.model, config.revision)
            factory.return_value.apply_chat_template.assert_called_once_with(
                messages, tokenize=True, add_generation_prompt=True, enable_thinking=False, return_dict=False)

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

    def test_structured_decoding_is_bound_to_cache_and_keeps_ordinary_calls(self):
        """Schema changes cannot reuse another contract's cache or change ordinary JSON calls."""
        from policy_rlaif.rrd.construction import FilterVerdict, Proposals
        from policy_rlaif.schemas import digest
        response = {"model": "test-model", "choices": [{"finish_reason": "stop", "message": {"content": '{}'}}]}
        proposal_schemas = [Proposals.model_json_schema() for _ in range(2)]
        for schema, limit in zip(proposal_schemas, (4, 16)):
            schema["properties"]["candidates"]["maxItems"] = limit
        with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = Response(response)
            service = JSONModelService(self.config(), Path(directory))
            for schema in [None, FilterVerdict.model_json_schema(), Proposals.model_json_schema(), *proposal_schemas]:
                service.generate("system", {}, 17, response_schema=schema)
                request = json.loads(opener.return_value.open.call_args.args[0].data)
                expected = {"type": "json_object"} if schema is None else {
                    "type": "json_schema", "json_schema": {"name": schema["title"], "schema": schema}}
                self.assertEqual(request["response_format"], expected)
                key = digest({"config": service.config.model_dump(exclude={"max_concurrency"}), "body": request})
                self.assertTrue((Path(directory) / (key + ".json")).exists())
                service.generate("system", {}, 17, response_schema=schema)
                self.assertTrue(service.calls[-1]["cache_hit"])
            self.assertEqual(opener.return_value.open.call_count, 5)
            self.assertIn("evidence_family_ids", FilterVerdict.model_json_schema()["required"])
            # Structured decoding does not replace local validation or invent missing fields.
            with self.assertRaises(ValueError):
                FilterVerdict.model_validate_json('{"keep": false, "reason": "missing evidence"}')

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

    def test_unsupported_schema_stops_without_unconstrained_fallback(self):
        """A server rejecting structured decoding must not trigger another output mode."""
        from urllib.error import HTTPError
        from policy_rlaif.rrd.construction import FilterVerdict
        with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.side_effect = HTTPError('http://localhost', 400, 'unsupported', {}, None)
            service = JSONModelService(self.config(), Path(directory))
            with self.assertRaisesRegex(RuntimeError, 'HTTP 400'):
                service.generate('system', {}, 17, response_schema=FilterVerdict.model_json_schema())
            self.assertEqual(opener.return_value.open.call_count, 1)
            self.assertEqual(json.loads(opener.return_value.open.call_args.args[0].data)['response_format']['type'], 'json_schema')
            self.assertEqual(len(service.calls), 1)

    def test_restarted_failures_preserve_attempt_cost_ledger(self):
        """Repeating an interrupted request cannot erase previously incurred attempts."""
        with tempfile.TemporaryDirectory() as directory, patch("policy_rlaif.models.service.build_opener") as opener, patch("policy_rlaif.models.service.time.sleep"):
            opener.return_value.open.return_value = Response({})
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    JSONModelService(self.config(), Path(directory)).generate("system", {}, 1)
            rows = json.loads(next(Path(directory).glob("*.attempts.json")).read_text())
            self.assertEqual([row["attempt"] for row in rows], [1, 2, 3, 4])

    def test_teacher_validation_uses_reference_service_wrapper(self):
        """The real service adapter emits score-compatible held-out predictions without silver."""
        from policy_rlaif.evaluation.runner import infer_teacher_service, GoldRecord, score_predictions
        from policy_rlaif.experiment import load_inputs
        from policy_rlaif.io import read_jsonl
        from policy_rlaif.schemas import Query, ModerationOutput
        root = Path(__file__).resolve().parents[1]
        policy, taxonomy = load_inputs(root / "data/examples/policy.json", root / "data/examples/taxonomy.json")
        query = Query(query_id="validation-test", family_id="validation-test", text="Test input",
                      split="validation", is_synthetic=True)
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
