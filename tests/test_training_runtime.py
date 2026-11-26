"""Production-loop CPU tests with tiny local substitutes; no real-model/GPU claims."""
import importlib.util
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from policy_rlaif.io import read_json, read_jsonl, write_json, write_jsonl
from policy_rlaif.schemas import AIReference, ExperimentConfig, PolicySnapshot, RubricBank, Taxonomy, digest
from policy_rlaif.constitution import FullPolicyRetriever, TextContextRenderer
from policy_rlaif.models.student.qwen import ModelConfig
from policy_rlaif.rewards import ReferenceReward
from policy_rlaif.training.checkpoints import verify_checkpoint
from policy_rlaif.training.runtime import train_external, validate_training_request, rollout_generation_config

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(importlib.util.find_spec("torch") and importlib.util.find_spec("transformers"),
                     "optional CPU training-stack integration")
class RuntimeTests(unittest.TestCase):
    """Exercise real optimizer/RNG/checkpoint code using explicitly test-only model inputs."""

    def setUp(self):
        """Construct isolated nonresearch test records; patch only CUDA and model loading."""
        import torch
        from policy_rlaif.pipeline import prepare, references_stage
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        fixture = self.root / "fixture"
        prepare(ROOT / "data/examples", ROOT / "configs/mock.json", fixture)
        references_stage(fixture)
        original = AIReference.model_validate(read_jsonl(fixture / "references.jsonl")[0])
        self.taxonomy = Taxonomy.model_validate({**read_json(fixture / "taxonomy.json"), "is_fixture": False})
        self.policy = PolicySnapshot.model_validate({**read_json(fixture / "policy.json"), "is_fixture": False,
            "taxonomy_hash": digest(self.taxonomy), "content_hash": ""})
        self.bank = RubricBank.model_validate({**read_json(fixture / "rubrics.json"), "is_fixture": False,
            "rubric_source": "manual", "policy_hash": self.policy.content_hash,
            "taxonomy_hash": digest(self.taxonomy), "content_hash": ""})
        query = original.query.model_copy(update={"split": "train", "is_synthetic": True, "is_fixture": False})
        ids, metadata = FullPolicyRetriever().retrieve(query, self.policy)
        self.reference = original.model_copy(update={"query": query, "is_mock": False,
            "teacher_model": "unit-test-only", "teacher_revision": "b" * 40,
            "served_precision": "fp8_dynamic_w8", "quantization": "fp8",
            "kv_cache_dtype": "bf16", "vllm_version": "fixture-test",
            "policy_hash": self.policy.content_hash, "taxonomy_hash": digest(self.taxonomy),
            "rubric_hash": self.bank.content_hash,
            "context": TextContextRenderer(self.taxonomy).render(self.policy, ids, metadata)})
        self.release = {"policy_hash": self.policy.content_hash, "training_approved": True,
                        "reviewers": ["simulated-unit-test-only"], "status": "approved_frozen"}
        self.config = ExperimentConfig(backend="torch", model="unit-test-only", model_revision="a" * 40,
            initialization="base", max_steps=2, target_groups=2, max_attempted_groups=4, group_size=2,
            dynamic_sampling=True, uniform_fraction=0.5, method="sft", max_prompt_length=32)
        self.profile = ModelConfig(model="unit-test-only", revision="a" * 40, dtype="float32")
        reference = self.reference

        class Tokenizer:
            """Two-token prompt and one-token JSON stand-in, unrelated to model quality."""
            eos_token_id, pad_token_id, bos_token_id = 2, 0, 1

            def apply_chat_template(self, *args, **kwargs):
                """Return a fixed local prompt tensor; template behavior is tested separately."""
                return torch.tensor([[1, 5]])

            def encode(self, *args, **kwargs):
                """Encode the reference as a single test vocabulary item."""
                return [3]

            def decode(self, tokens, **kwargs):
                """Return either valid reference JSON or malformed JSON based on the token."""
                return reference.output.model_dump_json() if int(tokens[0]) == 3 else "{"

            def save_pretrained(self, path):
                """Persist a minimal tokenizer marker for checkpoint integrity tests."""
                write_json(Path(path) / "tokenizer_config.json", {"test_only": True})

        class TinyModel(torch.nn.Module):
            """Differentiable test logits and sampled binary responses with an EOS marker."""

            def __init__(self):
                """Allocate eight CPU logits; no pretrained weights are used."""
                super().__init__()
                self.logits = torch.nn.Parameter(torch.zeros(8))
                self.generation_config = None

            def forward(self, input_ids, logits_to_keep, **kwargs):
                """Return broadcast logits retaining the production alignment contract."""
                from types import SimpleNamespace
                return SimpleNamespace(logits=self.logits.expand(1, logits_to_keep, 8))

            def generate(self, input_ids, **kwargs):
                """Use torch RNG so restored rollout sampling affects subsequent updates."""
                token = 3 + int(torch.randint(2, (1,)))
                return torch.cat((input_ids, torch.tensor([[token, 2]])), dim=1)

            def save_pretrained(self, path):
                """Persist weights plus base identity in a temporary test checkpoint."""
                Path(path).mkdir(parents=True, exist_ok=True)
                torch.save(self.state_dict(), Path(path) / "adapter_model.safetensors")
                write_json(Path(path) / "adapter_config.json", {
                    "base_model_name_or_path": "unit-test-only", "revision": "a" * 40})

        self.tokenizer = Tokenizer()
        self.model_type = TinyModel
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for name in ("synchronize", "reset_peak_memory_stats", "manual_seed_all", "set_rng_state_all"):
            self.stack.enter_context(patch("torch.cuda." + name))
        self.stack.enter_context(patch("torch.cuda.max_memory_allocated", return_value=0))
        self.stack.enter_context(patch("torch.cuda.get_rng_state_all", return_value=[]))
        self.stack.enter_context(patch("policy_rlaif.training.runtime._prompt_tokens", return_value=torch.tensor([[1, 5]])))
        self.loader = self.stack.enter_context(patch("policy_rlaif.training.runtime.load_student", side_effect=self.load))

    def load(self, profile):
        """Restore only local test weights when the production loader requests an adapter."""
        import torch
        model = self.model_type()
        if profile.adapter_path:
            model.load_state_dict(torch.load(Path(profile.adapter_path) / "adapter_model.safetensors", weights_only=True))
        return model, self.tokenizer

    def run_training(self, name, config=None, resume=None, stop=None):
        """Run production orchestration against test-only references and a CPU model."""
        config = config or self.config
        return train_external([self.reference], config, self.profile,
            ReferenceReward(self.policy, self.taxonomy, self.bank, config), self.root / name,
            resume=resume, policy_release=self.release, stop_after_step=stop)

    def test_sft_and_rl_resume_match_uninterrupted_updates(self):
        """Both methods restore optimizer, sampling RNG and step, then perform real updates."""
        import torch
        for method in ("sft", "rl"):
            config = self.config.model_copy(update={"method": method})
            continuous = self.run_training(method + "-continuous", config)
            checkpoint = self.run_training(method + "-resumed", config, stop=1)
            self.assertFalse((checkpoint.parent / "completion.json").exists())
            verify_checkpoint(checkpoint)
            resumed = self.run_training(method + "-resumed", config, resume=checkpoint)
            actual = torch.load(resumed / "adapter_model.safetensors", weights_only=True)["logits"]
            expected = torch.load(continuous / "adapter_model.safetensors", weights_only=True)["logits"]
            torch.testing.assert_close(actual, expected, rtol=0, atol=0)
            self.assertTrue(bool(torch.any(actual != 0)))
            metrics = read_jsonl(resumed.parent / "training_metrics.jsonl")
            self.assertEqual([m["step"] for m in metrics], [1, 2])
            self.assertTrue(all(m["gradient_norm"] > 0 for m in metrics))
            self.assertEqual(read_jsonl(resumed.parent / "sessions.jsonl")[-1]["start_step"], 1)

    def test_checkpoint_retention_keeps_grid_and_latest(self):
        """Non-grid checkpoints are logged then pruned only after a newer checkpoint exists."""
        config = self.config.model_copy(update={"max_steps": 3, "checkpoint_retention_interval": 2})
        checkpoint = self.run_training("retention", config, stop=1)
        self.assertTrue(checkpoint.is_dir())
        final = self.run_training("retention", config, resume=checkpoint)
        run = final.parent
        self.assertEqual(sorted(p.name for p in run.glob("checkpoint-*")), ["checkpoint-2", "checkpoint-3"])
        self.assertEqual([row["step"] for row in read_jsonl(run / "checkpoint_pruning.jsonl")], [1])
        self.assertEqual([row["step"] for row in read_jsonl(run / "training_metrics.jsonl")], [1, 2, 3])
        verify_checkpoint(run / "checkpoint-2")

    def test_tampering_changed_inputs_and_noop_resume_fail(self):
        """Resume cannot accept changed state, changed budgets, or an already finished run."""
        checkpoint = self.run_training("tamper", stop=1)
        with self.assertRaisesRegex(ValueError, "matching inputs"):
            self.run_training("tamper", self.config.model_copy(update={"max_steps": 3}), resume=checkpoint)
        with (checkpoint / "adapter_model.safetensors").open("ab") as stream:
            stream.write(b"tampered")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            self.run_training("tamper", resume=checkpoint)
        self.run_training("finished")
        with self.assertRaisesRegex(ValueError, "additional update"):
            self.run_training("finished", resume=self.root / "finished/checkpoint-2")

    def test_sampling_cap_retains_all_attempts_without_checkpoint(self):
        """All-zero reward batches exhaust the cap rather than manufacture training signal."""
        config = self.config.model_copy(update={"method": "rl", "uniform_fraction": 0.0})
        with patch.object(self.tokenizer, "decode", return_value="{"):
            with self.assertRaisesRegex(RuntimeError, "cap reached"):
                self.run_training("cap", config)
        rows = read_jsonl(self.root / "cap/rollouts.jsonl")
        self.assertEqual(sum("raw" in row for row in rows), config.max_attempted_groups * config.group_size)
        self.assertFalse(list((self.root / "cap").glob("checkpoint-*")))

    def test_fill_uniform_handles_equal_invalid_rewards_without_inventing_signal(self):
        """EOS-bearing invalid responses fill the batch but still have zero advantages."""
        config = self.config.model_copy(update={"method": "rl", "uniform_fraction": 0.0,
                                                "cap_policy": "fill_uniform", "max_steps": 1})
        with patch.object(self.tokenizer, "decode", return_value="{"):
            final = self.run_training("filled-invalid", config)
        metrics = read_jsonl(final.parent / "training_metrics.jsonl")[0]
        self.assertTrue(metrics["cap_hit"])
        self.assertEqual(metrics["filled_uniform_groups"], config.target_groups)
        self.assertEqual(metrics["gradient_norm"], 0)
        self.assertEqual(metrics["generated_tokens_including_discarded"],
                         config.max_attempted_groups * config.group_size * 2)
        self.assertEqual(metrics["forward_tokens"] + metrics["backward_tokens"],
                         metrics["processed_prompt_tokens"] + metrics["processed_completion_tokens"])

    def test_group_generation_scores_each_candidate_without_padding(self):
        """One num_return_sequences call per group; each candidate is cut at its own EOS."""
        import torch
        config = self.config.model_copy(update={"method": "rl", "max_steps": 1})
        self.profile = self.profile.model_copy(update={"rollout_group_generation": True})
        calls = []

        def generate(model, input_ids, **kwargs):
            """Candidate 0 is valid and padded after EOS; candidate 1 is invalid and longer."""
            calls.append(kwargs.get("num_return_sequences", 1))
            rows = torch.tensor([[3, 2, 0], [4, 4, 2]])[:calls[-1]]
            return torch.cat((input_ids.repeat(calls[-1], 1), rows), dim=1)
        with patch.object(self.model_type, "generate", generate):
            final = self.run_training("group", config)
        rows = [row for row in read_jsonl(final.parent / "rollouts.jsonl") if "candidate" in row]
        groups = {row["attempt"] for row in rows}
        self.assertEqual(calls, [config.group_size] * len(groups))
        self.assertEqual([(row["candidate"], row["completion_tokens"], row["truncated"]) for row in rows],
                         [(0, 2, False), (1, 3, False)] * len(groups))
        self.assertTrue(all(row["generation_and_scoring_seconds"] >= 0 for row in rows))
        metrics = read_jsonl(final.parent / "training_metrics.jsonl")[0]
        self.assertEqual(metrics["generated_tokens_including_discarded"], 5 * len(groups))
        self.assertEqual(read_json(final.parent / "training_lock.json")["model"]["rollout_group_generation"], True)

    def test_sequential_rollouts_remain_the_default(self):
        """Without rollout_group_generation every candidate keeps its own generate call."""
        import torch
        config = self.config.model_copy(update={"method": "rl", "max_steps": 1})
        calls = []

        def generate(model, input_ids, **kwargs):
            """Record that the original one-candidate call shape is used."""
            calls.append(kwargs.get("num_return_sequences"))
            return torch.cat((input_ids, torch.tensor([[3 + len(calls) % 2, 2]])), dim=1)
        with patch.object(self.model_type, "generate", generate):
            final = self.run_training("sequential", config)
        rows = [row for row in read_jsonl(final.parent / "rollouts.jsonl") if "candidate" in row]
        self.assertEqual(calls, [None] * len(rows))
        self.assertNotIn("rollout_group_generation", read_json(final.parent / "training_lock.json")["model"])

    def test_token_budget_stops_at_a_verified_checkpoint(self):
        """An update may cross the budget once; exhausted-budget resume must fail before loading."""
        config = self.config.model_copy(update={"max_budget_tokens": 1})
        checkpoint = self.run_training("budget", config)
        verify_checkpoint(checkpoint)
        stop = read_json(checkpoint.parent / "budget_stop.json")
        self.assertEqual(stop["step"], 1)
        self.assertEqual(stop["cumulative_budget_tokens"], 8)
        self.assertEqual(stop["overshoot_tokens"], 7)
        self.assertFalse((checkpoint.parent / "completion.json").exists())
        calls = self.loader.call_count
        with self.assertRaisesRegex(ValueError, "budget is already exhausted"):
            self.run_training("budget", config, resume=checkpoint)
        self.assertEqual(self.loader.call_count, calls)

    def test_all_truncated_refill_stays_bounded(self):
        """Uniform refill cannot turn truncated completions into loss-bearing responses."""
        import torch
        config = self.config.model_copy(update={"method": "rl", "uniform_fraction": 0.0,
                                                "cap_policy": "fill_uniform"})
        with patch.object(self.model_type, "generate", return_value=torch.tensor([[1, 5, 3, 4]])):
            with self.assertRaisesRegex(RuntimeError, "cap reached"):
                self.run_training("refill-truncated", config)
        rows = read_jsonl(self.root / "refill-truncated/rollouts.jsonl")
        self.assertEqual(sum("raw" in row for row in rows),
                         2 * config.max_attempted_groups * config.group_size)

    def test_resume_recovers_missing_metric_but_rejects_conflicts(self):
        """Simulate interruption after checkpoint publication but before ledger append."""
        checkpoint = self.run_training("metric-recovery", stop=1)
        path = checkpoint.parent / "training_metrics.jsonl"
        write_jsonl(path, [])
        self.run_training("metric-recovery", resume=checkpoint)
        rows = read_jsonl(path)
        self.assertEqual([row["step"] for row in rows], [1, 2])
        self.assertEqual(rows[0], read_json(checkpoint / "update_metrics.json"))
        self.assertGreater(rows[0]["step_wall_seconds"], rows[0]["checkpoint_write_seconds"])
        checkpoint = self.run_training("metric-conflict", stop=1)
        row = read_json(checkpoint / "update_metrics.json")
        write_jsonl(checkpoint.parent / "training_metrics.jsonl", [{**row, "loss": row["loss"] + 1}])
        with self.assertRaisesRegex(ValueError, "metrics conflict"):
            self.run_training("metric-conflict", resume=checkpoint)

    def test_b2_initialization_requires_adapter_and_filters_are_disabled(self):
        """B2 initialization needs the shared B2-1 adapter; rollout sampling matches the RL softmax."""
        config = self.config.model_copy(update={"initialization": "B2"})
        with self.assertRaisesRegex(ValueError, "shared B2-1 adapter_path"):
            validate_training_request([self.reference], config, self.profile,
                ReferenceReward(self.policy, self.taxonomy, self.bank, config), self.release)
        generation = rollout_generation_config(self.tokenizer, 16)
        self.assertEqual((generation.top_k, generation.top_p, generation.temperature,
                          generation.repetition_penalty, generation.min_p), (0, 1.0, 1.0, 1.0, 0.0))

    def test_all_truncated_groups_cannot_fill_uniform_slots(self):
        """Even uniform sampling cannot train a batch containing no loss-bearing tokens."""
        import torch
        config = self.config.model_copy(update={"method": "rl", "uniform_fraction": 1.0})
        with patch.object(self.model_type, "generate", return_value=torch.tensor([[1, 5, 3, 4]])):
            with self.assertRaisesRegex(RuntimeError, "cap reached"):
                self.run_training("truncated", config)
        rows = read_jsonl(self.root / "truncated/rollouts.jsonl")
        self.assertTrue(all(row["truncated"] for row in rows if "raw" in row))
        self.assertFalse(any(row["group_selected"] for row in rows if "group_selected" in row))

    def test_reference_context_must_match_the_frozen_constitution(self):
        """A valid policy hash cannot conceal altered prompt text in a reference record."""
        altered = self.reference.model_copy(update={"context": self.reference.context.model_copy(update={"text": "changed"})})
        with self.assertRaisesRegex(ValueError, "reference context"):
            validate_training_request([altered], self.config, self.profile,
                ReferenceReward(self.policy, self.taxonomy, self.bank, self.config), self.release)

    def test_validation_and_test_never_enter_gradient_updates(self):
        """Even well-formed real reference records must use training inputs only."""
        for split in ("validation", "test", "rubric"):
            reference = self.reference.model_copy(update={"query": self.reference.query.model_copy(update={"split": split})})
            with self.assertRaisesRegex(ValueError, "train"):
                validate_training_request([reference], self.config, self.profile,
                    ReferenceReward(self.policy, self.taxonomy, self.bank, self.config), self.release)


    def test_teacher_precision_provenance_is_not_interchangeable(self):
        """A foreign precision is rejected before any model allocation or update."""
        foreign=self.reference.model_copy(update={"kv_cache_dtype":"fp8"})
        other_query=self.reference.query.model_copy(update={
            "query_id":"other-test-query", "family_id":"other-test-family",
            "text":"Another independent fixture input"})
        mixed=self.reference.model_copy(update={"query":other_query, "vllm_version":"different-test-version"})
        for references in ([foreign], [self.reference, mixed]):
            with self.assertRaisesRegex(ValueError,"mixed|precision"):
                train_external(references, self.config, self.profile,
                    ReferenceReward(self.policy,self.taxonomy,self.bank,self.config),
                    self.root/"mixed-precision",policy_release=self.release)
        self.loader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
