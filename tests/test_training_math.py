"""Small CPU-tensor checks of the actual DAPO objective and gradient path."""
import importlib.util
import unittest

from policy_rlaif.training.dapo import advantages, token_loss
from policy_rlaif.models.guards.qwen_guard import parse_output as parse_qwen
from policy_rlaif.models.guards.llama_guard import parse_output as parse_llama


class TrainingMathTest(unittest.TestCase):
    """Protect normalization, asymmetric clipping, and unscored guard states."""

    def test_group_advantages(self):
        """Zero-variance groups have zero signal; group values sum to approximately zero."""
        self.assertEqual(advantages([1, 1, 1, 1]), [0, 0, 0, 0])
        values = advantages([0, 1, 0, 1])
        self.assertAlmostEqual(sum(values), 0)
        self.assertGreater(values[1], 0)
        with self.assertRaises(ValueError):
            advantages([float("nan"), 1])

    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional torch CPU verification")
    def test_clipping_masking_and_gradient(self):
        """Positive clipped tokens have zero gradient; masked tokens never contribute."""
        import torch
        current = torch.tensor([0.0, 1.0, 0.0], requires_grad=True)
        loss = token_loss(current, torch.zeros(3), 1.0, torch.tensor([1.0, 1.0, 0.0]), 0.2, 0.28, 2)
        self.assertAlmostEqual(float(loss.detach()), -(1 + 1.28) / 2, places=6)
        loss.backward()
        torch.testing.assert_close(current.grad, torch.tensor([-0.5, 0.0, 0.0]))
        negative = torch.tensor([-1.0], requires_grad=True)
        clipped = token_loss(negative, torch.zeros(1), -1, torch.ones(1), 0.2, 0.28, 1)
        self.assertAlmostEqual(float(clipped.detach()), 0.8, places=6)
        clipped.backward()
        self.assertEqual(float(negative.grad), 0)

    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional torch CPU verification")
    def test_optimizer_updates_a_parameter(self):
        """A real CPU optimizer step changes a parameter through the production loss function."""
        import torch
        logits = torch.nn.Parameter(torch.tensor([0.0, 0.0]))
        optimizer = torch.optim.SGD([logits], lr=0.1)
        old = logits.detach().log_softmax(0)
        loss = token_loss(logits.log_softmax(0), old, 1, torch.tensor([1.0, 0.0]), 0.2, 0.28, 1)
        loss.backward()
        optimizer.step()
        self.assertGreater(float(logits[0].detach()), float(logits[1].detach()))

    def test_informative_range_boundary_and_uniform_fill(self):
        """The threshold is strict, and equal-reward batches fill without claimed signal."""
        from policy_rlaif.schemas import ExperimentConfig
        from policy_rlaif.training.groups import is_informative, select_groups
        config = ExperimentConfig(informative_rule="range", informative_threshold=0.5,
            dynamic_sampling=True, uniform_fraction=0, cap_policy="fill_uniform")
        self.assertFalse(is_informative([0, 0.5], config))
        self.assertTrue(is_informative([0, 0.5001], config))
        for value in (-1, 1):
            groups, stats = select_groups(lambda i: {"query_id": str(i), "rewards": [value] * 4}, config)
            self.assertEqual(len(groups), config.target_groups)
            self.assertEqual(stats["filled_uniform_groups"], config.target_groups)
            self.assertEqual(stats["informative_all_attempts_ratio"], 0)

    def test_native_guard_parsing(self):
        """Controversial remains unmappable and native categories are never research labels."""
        self.assertIsNone(parse_qwen("Safety: Controversial\nCategories: None")["decision"])
        self.assertEqual(parse_llama("unsafe\nS1,S2")["native_categories"], ["S1", "S2"])
        for invalid in ("safe\nunsafe", "safe\nS1", "probably safe"):
            with self.assertRaises(ValueError):
                parse_llama(invalid)


@unittest.skipUnless(importlib.util.find_spec("transformers") and importlib.util.find_spec("peft"), "optional pinned HF integration")
class ModelIntegrationTest(unittest.TestCase):
    """Exercise installed model APIs using random tiny weights, never remote weights."""

    def test_qwen_lora_text_backward(self):
        """The Qwen multimodal model class can train text completions through LoRA."""
        import torch
        from transformers import Qwen3_5Config, Qwen3_5ForConditionalGeneration
        from peft import LoraConfig, get_peft_model
        from policy_rlaif.training.runtime import _completion_log_probs
        config = Qwen3_5Config(
            text_config=dict(vocab_size=64, hidden_size=32, intermediate_size=64,
                num_hidden_layers=1, num_attention_heads=2, num_key_value_heads=1, head_dim=16,
                layer_types=["full_attention"], eos_token_id=2, pad_token_id=0),
            vision_config=dict(depth=1, hidden_size=32, intermediate_size=64, num_heads=2, out_hidden_size=32),
            image_token_id=60, video_token_id=61, vision_start_token_id=62, vision_end_token_id=63)
        model = get_peft_model(Qwen3_5ForConditionalGeneration(config), LoraConfig(
            r=2, lora_alpha=4, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM"))
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model.train()
        values = _completion_log_probs(model, torch.tensor([[1, 3, 4, 5, 2]]), 3)
        self.assertEqual(tuple(values.shape), (2,))
        with torch.no_grad():
            full = model(input_ids=torch.tensor([[1, 3, 4, 5, 2]]), use_cache=False).logits
            expected = full[:, 2:-1].float().log_softmax(-1).gather(-1, torch.tensor([[[5], [2]]])).flatten()
        torch.testing.assert_close(values.detach(), expected)
        (-values.mean()).backward()
        self.assertTrue(any(p.grad is not None and bool(torch.any(p.grad != 0))
                            for p in model.parameters() if p.requires_grad))

    def test_tokenizer_return_contract(self):
        """A real local tokenizer produces a tensor with the explicit v5 return contract."""
        import torch
        from tokenizers import Tokenizer, models
        from transformers import PreTrainedTokenizerFast
        tokenizer = PreTrainedTokenizerFast(tokenizer_object=Tokenizer(models.WordLevel(
            {"[UNK]": 0, "hello": 1}, unk_token="[UNK]")), unk_token="[UNK]")
        tokenizer.chat_template = "{{ messages[0]['content'] }}"
        values = tokenizer.apply_chat_template([{"role": "user", "content": "hello"}],
            tokenize=True, return_tensors="pt", return_dict=False)
        self.assertIsInstance(values, torch.Tensor)
        self.assertEqual(values.tolist(), [[1]])

    def test_rollout_logits_are_not_filtered_by_model_defaults(self):
        """HF generation scores equal raw logits after resetting inherited sampling filters."""
        import torch
        from types import SimpleNamespace
        from transformers import GPT2Config, GPT2LMHeadModel, GenerationConfig
        from policy_rlaif.training.runtime import rollout_generation_config
        model = GPT2LMHeadModel(GPT2Config(vocab_size=8, n_embd=16, n_layer=1, n_head=2,
            bos_token_id=1, eos_token_id=2, pad_token_id=0, resid_pdrop=0, embd_pdrop=0, attn_pdrop=0))
        model.eval()
        model.generation_config = GenerationConfig(top_k=1, top_p=0.1, repetition_penalty=2)
        model.generation_config = rollout_generation_config(SimpleNamespace(
            eos_token_id=2, pad_token_id=0, bos_token_id=1), 3)
        with torch.no_grad():
            output = model.generate(input_ids=torch.tensor([[1, 3]]), attention_mask=torch.ones(1, 2, dtype=torch.long),
                                    output_scores=True, output_logits=True, return_dict_in_generate=True)
        for scores, logits in zip(output.scores, output.logits):
            torch.testing.assert_close(scores, logits)
            self.assertTrue(bool(torch.isfinite(scores).all()))
