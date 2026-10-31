"""CPU-only service orchestration tests; no real model-performance evidence."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from policy_rlaif.experiment import load_inputs, prepare_construction, bootstrap_bank
from policy_rlaif.models.service import JSONModelService, ServiceConfig, ServiceTeacher
from policy_rlaif.models.teacher import adjudicate_query
from policy_rlaif.constitution import FullPolicyRetriever, TextContextRenderer
from policy_rlaif.schemas import Query, ModerationOutput, digest
from test_model_service import Response

ROOT = Path(__file__).resolve().parents[1]

class ServiceWorkflowTests(unittest.TestCase):
    """Preserve ordering, second-pass semantics and stage-independent hashes."""

    def setUp(self):
        """Load fixture-only policy and deterministic response contracts."""
        self.policy, self.taxonomy = load_inputs(ROOT / "data/examples/policy.json", ROOT / "data/examples/taxonomy.json")
        self.output = ModerationOutput(decision="allow", category="none", severity="none",
            policy_clause_ids=[], evidence_spans=[], exception="none",
            rationale_summary="Fixture only.", escalation_reason="none")
        self.config = ServiceConfig(model="test-model", revision="a" * 40,
            base_url="http://localhost:8000/v1", second_pass_mode="self_consistency")
        self.queries = [Query(query_id=f"q{i}", family_id=f"f{i}", text=f"fixture {i}",
                             split="rubric", is_synthetic=True) for i in range(2)]

    def response(self, raw):
        """Wrap an output in the OpenAI-compatible response schema."""
        return Response({"model": "test-model", "choices": [{"finish_reason": "stop",
                        "message": {"content": raw}}], "usage": {"prompt_tokens": 10, "completion_tokens": 4}})

    def test_concurrent_cache_is_ordered_and_reused(self):
        """Scheduling concurrency cannot change the request cache or duplicate calls."""
        with tempfile.TemporaryDirectory() as folder, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = self.response(self.output.model_dump_json())
            requests = [("system", {"query": i}, i) for i in range(4)]
            first = JSONModelService(self.config, Path(folder)).generate_many(requests)
            second_service = JSONModelService(self.config.model_copy(update={"max_concurrency": 4}), Path(folder))
            self.assertEqual(first, second_service.generate_many(requests))
            self.assertEqual([row["seed"] for row in second_service.calls], list(range(4)))
            self.assertEqual(opener.return_value.open.call_count, 4)
            self.assertTrue(all(row["cache_hit"] for row in second_service.calls))

    def test_invalid_first_pass_uses_temperature_and_remains_hard(self):
        """A valid second answer cannot repair an invalid first judgment into silver."""
        with tempfile.TemporaryDirectory() as folder, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.side_effect = [self.response("{}"), self.response(self.output.model_dump_json())]
            service = JSONModelService(self.config, Path(folder))
            result = adjudicate_query(self.queries[0], self.policy, self.taxonomy,
                bootstrap_bank(self.policy, self.taxonomy), ServiceTeacher(service),
                FullPolicyRetriever(), TextContextRenderer(self.taxonomy), 17)
            bodies = [json.loads(call.args[0].data) for call in opener.return_value.open.call_args_list]
            self.assertEqual([body["temperature"] for body in bodies], [0, 0.7])
            self.assertEqual([body["seed"] for body in bodies], [17, 18])
            self.assertIsNone(result["output"])
            self.assertEqual(len(result["attempts"]), 2)

    def test_stage_hashes_match_and_changed_intermediates_fail(self):
        """Teacher then student equals all, without Teacher calls during stage two."""
        with tempfile.TemporaryDirectory() as folder, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = self.response(self.output.model_dump_json())
            root = Path(folder)
            def service():
                """Create a new client sharing a deterministic fixture cache."""
                return JSONModelService(self.config, root / "cache")
            all_result = prepare_construction(self.queries, self.policy, self.taxonomy,
                service(), service(), 2, 17, root / "all.json")
            prepare_construction(self.queries, self.policy, self.taxonomy,
                service(), service(), 2, 17, root / "split.json", stage="teacher")
            with patch.object(ServiceTeacher, "adjudicate", side_effect=AssertionError("Teacher must be offline")):
                split_result = prepare_construction(self.queries, self.policy, self.taxonomy,
                    service(), service(), 2, 17, root / "split.json", stage="student", resume=True)
            self.assertEqual(digest(all_result), digest(split_result))
            prepare_construction(self.queries, self.policy, self.taxonomy,
                service(), service(), 2, 17, root / "tamper.json", stage="teacher")
            (root / "tamper.prepare/teacher-000000.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                prepare_construction(self.queries, self.policy, self.taxonomy,
                    service(), service(), 2, 17, root / "tamper.json", stage="student", resume=True)

    def test_precision_identity_is_mandatory(self):
        """Missing or incompatible serving precision never produces a real identity."""
        with self.assertRaisesRegex(ValueError, "FP8"):
            self.config.teacher_identity()
        configured = self.config.model_copy(update={"served_precision": "fp8_dynamic_w8",
            "quantization": "fp8", "kv_cache_dtype": "bf16", "vllm_version": "0.18.1"})
        self.assertEqual(configured.teacher_identity()["vllm_version"], "0.18.1")
        with self.assertRaisesRegex(ValueError, "identity file"):
            configured.verify_teacher_server()

    def test_category_warning_is_recorded_without_a_second_attempt(self):
        """Advisory semantic checks must not turn an answer into resampling or a hard case."""
        clause = next(c for c in self.policy.clauses if c.category != "none")
        raw = self.output.model_copy(update={"policy_clause_ids": [clause.clause_id]}).model_dump_json()
        with tempfile.TemporaryDirectory() as folder, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = self.response(raw)
            service = JSONModelService(self.config, Path(folder))
            result = adjudicate_query(self.queries[0], self.policy, self.taxonomy,
                bootstrap_bank(self.policy, self.taxonomy), ServiceTeacher(service),
                FullPolicyRetriever(), TextContextRenderer(self.taxonomy), 17)
            self.assertEqual(result["output"].model_dump_json(), raw)
            self.assertEqual(len(result["attempts"]), 1)
            self.assertEqual(result["attempts"][0].category_warnings[0]["action"], "human_review_only")

    def test_prompt_revision_prevents_resume_and_cached_answer_reuse(self):
        """A changed prompt cannot silently reuse old stage results or request-cache entries."""
        from policy_rlaif.models.teacher import student_prompt
        with tempfile.TemporaryDirectory() as folder, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = self.response(self.output.model_dump_json())
            root = Path(folder)
            service = JSONModelService(self.config, root / "cache")
            prepare_construction(self.queries, self.policy, self.taxonomy,
                service, service, 2, 17, root / "pilot.json", stage="teacher")
            calls_before = opener.return_value.open.call_count
            with patch("policy_rlaif.experiment.PROMPT_VERSION", "different-contract"):
                with self.assertRaisesRegex(ValueError, "identical inputs"):
                    prepare_construction(self.queries, self.policy, self.taxonomy,
                        service, service, 2, 17, root / "pilot.json", stage="student", resume=True)
            self.assertEqual(opener.return_value.open.call_count, calls_before)
            context = TextContextRenderer(self.taxonomy).render(self.policy,
                *FullPolicyRetriever().retrieve(self.queries[0], self.policy))
            revised = student_prompt(self.queries[0], context)
            service.generate("system", {"task": "historical fixture contract"}, 17)
            service.generate("system", {"task": revised}, 17)
            self.assertFalse(service.calls[-1]["cache_hit"])
            self.assertNotEqual(service.calls[-2]["prompt_sha256"], service.calls[-1]["prompt_sha256"])
            service.generate("system", {"task": revised}, 17)
            self.assertTrue(service.calls[-1]["cache_hit"])

    def test_failed_construction_keeps_exclusions_and_costs(self):
        """Invalid references cannot create a bank, but their raw evidence and costs survive."""
        from policy_rlaif.io import read_json, read_jsonl
        with tempfile.TemporaryDirectory() as folder, patch("policy_rlaif.models.service.build_opener") as opener:
            opener.return_value.open.return_value = self.response("{}")
            root = Path(folder)
            teacher = JSONModelService(self.config, root / "cache")
            student = JSONModelService(self.config, root / "cache")
            with self.assertRaisesRegex(ValueError, "fewer than two"):
                prepare_construction(self.queries, self.policy, self.taxonomy,
                                     teacher, student, 2, 17, root / "failed.json")
            report = read_json(root / "failed.exclusions.json")
            self.assertEqual((report["requested"], report["accepted"]), (2, 0))
            self.assertEqual(len(report["excluded"]), 2)
            self.assertEqual(len(read_jsonl(root / "failed.calls.jsonl")), 2)
            self.assertEqual(read_json(root / "failed.prepare/teacher-000000.json")["raw"], "{}")
            self.assertFalse((root / "failed.json").exists())
            self.assertFalse(student.calls)


    def test_transport_failure_does_not_drain_the_remaining_dataset(self):
        """Only bounded in-flight work can remain when an earlier request fails."""
        from policy_rlaif.models.service import ordered_parallel_map
        seen=[]
        def fail(item):
            """Record the attempted item and simulate a dead service."""
            seen.append(item)
            raise RuntimeError("service stopped")
        with self.assertRaisesRegex(RuntimeError, "service stopped"):
            list(ordered_parallel_map(fail, range(1000), 1))
        self.assertEqual(seen,[0])
