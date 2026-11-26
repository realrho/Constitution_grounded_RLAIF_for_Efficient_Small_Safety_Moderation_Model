"""Pure helpers and profile fields for batched evaluation and concurrent RL rollouts."""
import json
import unittest
from pathlib import Path

from policy_rlaif.models.student.qwen import ModelConfig, left_pad, trim_at_eos
from policy_rlaif.schemas import digest

ROOT = Path(__file__).resolve().parents[1]


class BatchedGenerationHelperTests(unittest.TestCase):
    """Padding and EOS handling must never move tokens between rows."""

    def test_left_pad_aligns_prompt_ends_and_masks_padding(self):
        """Shorter rows receive leading pad tokens with attention mask zero."""
        ids, mask = left_pad([[5, 6, 7], [8]], 0)
        self.assertEqual(ids, [[5, 6, 7], [0, 0, 8]])
        self.assertEqual(mask, [[1, 1, 1], [0, 0, 1]])
        self.assertEqual(left_pad([[1, 2]], 9), ([[1, 2]], [[1, 1]]))
        for rows in ([], [[1], []]):
            with self.assertRaisesRegex(ValueError, "nonempty"):
                left_pad(rows, 0)

    def test_trim_at_eos_keeps_completion_through_first_eos(self):
        """Trailing batch padding is dropped; pad tokens before EOS are model output."""
        self.assertEqual(trim_at_eos([3, 4, 2, 0, 0], 2), ([3, 4, 2], False))
        self.assertEqual(trim_at_eos([3, 0, 4, 2, 2], [2]), ([3, 0, 4, 2], False))
        self.assertEqual(trim_at_eos([3, 9, 2], [2, 9]), ([3, 9], False))
        self.assertEqual(trim_at_eos([3, 4, 5], 2), ([3, 4, 5], True))
        self.assertEqual(trim_at_eos([], [2]), ([], True))
        # When pad equals EOS, the first EOS still ends the row.
        self.assertEqual(trim_at_eos([3, 2, 2, 2], 2), ([3, 2], False))


class ExecutionProfileTests(unittest.TestCase):
    """New execution fields default to the original behavior and keep old profile hashes."""

    def test_defaults_are_omitted_from_profile_identity(self):
        """A profile without the new fields dumps and hashes exactly as before."""
        base = {"model": "Qwen/Qwen3Guard-Gen-4B", "revision": "a" * 40, "use_lora": False}
        profile = ModelConfig.model_validate(base)
        self.assertEqual((profile.inference_batch_size, profile.rollout_group_generation), (1, False))
        dumped = profile.model_dump()
        self.assertNotIn("inference_batch_size", dumped)
        self.assertNotIn("rollout_group_generation", dumped)
        explicit = ModelConfig.model_validate({**base, "inference_batch_size": 1, "rollout_group_generation": False})
        self.assertEqual(digest(explicit), digest(profile))
        batched = ModelConfig.model_validate({**base, "inference_batch_size": 8})
        self.assertNotEqual(digest(batched), digest(profile))
        self.assertEqual(ModelConfig.model_validate(batched.model_dump()), batched)
        with self.assertRaises(ValueError):
            ModelConfig.model_validate({**base, "inference_batch_size": 0})

    def test_student_profiles_use_bf16_batched_execution(self):
        """Both Student profiles load bf16 weights with LoRA and enable the faster loops."""
        for name in ("student.json", "student_b2.json"):
            with self.subTest(profile=name):
                raw = json.loads((ROOT / "configs/models" / name).read_text(encoding="utf-8"))
                profile = ModelConfig.model_validate(raw)
                self.assertEqual((profile.quantization, profile.dtype, profile.use_lora), ("none", "bfloat16", True))
                self.assertEqual(profile.inference_batch_size, 8)
                self.assertTrue(profile.rollout_group_generation)
                # Campaign/evaluation profiles are rebuilt from the training lock dump.
                self.assertEqual(ModelConfig.model_validate(profile.model_dump()), profile)


if __name__ == "__main__":
    unittest.main()
