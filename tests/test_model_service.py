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
