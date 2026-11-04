"""Exercise the real budget CLI with synthetic token counts, never model weights."""
import contextlib
import importlib.util
import io
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from policy_rlaif.experiment import load_queries

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('prompt_budget', ROOT / 'scripts/check_prompt_budget.py')
BUDGET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUDGET)


class PromptBudgetTest(unittest.TestCase):
    """Protect service limits, identity checks and unchanged local training budgets."""

    def run_budget(self, *, tokens=27299, capacity=262144, service=True,
                   overrides=None, additional=()):
        """Run the CLI in an isolated output directory and return its exit/report.

        Args: tokens/capacity are synthetic tokenizer/config facts; service selects
            service or local mode; overrides changes only the temporary profile;
            additional supplies invalid-option test cases.
        Returns (exit_code, JSON report or None). ValueError propagates on profile
        identity errors. No Hugging Face request, model load or CUDA call occurs.
        """
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            profile = json.loads((ROOT / 'configs/models/teacher_service.json').read_text())
            profile.update(overrides or {})
            (path / 'service.json').write_text(json.dumps(profile))
            args = ['budget', '--model', str(ROOT / 'configs/models/teacher.json'),
                    '--kind', 'teacher', '--queries', str(path / 'unused.jsonl'),
                    '--constitution', str(ROOT / 'constitution/community_guidelines/policy.json'),
                    '--taxonomy', str(ROOT / 'constitution/community_guidelines/taxonomy.json'),
                    '--out', str(path / 'budget.json')]
            if service:
                args += ['--service', '--service-profile', str(path / 'service.json')]
            args += list(additional)
            tokenizer = types.SimpleNamespace(apply_chat_template=lambda *a, **k: [0] * tokens)
            config = types.SimpleNamespace(get_text_config=lambda: types.SimpleNamespace(max_position_embeddings=capacity))
            transformers = types.SimpleNamespace(
                AutoTokenizer=types.SimpleNamespace(from_pretrained=lambda *a, **k: tokenizer),
                AutoConfig=types.SimpleNamespace(from_pretrained=lambda *a, **k: config))
            queries = load_queries(ROOT / 'data/queries/validation/queries.jsonl')[:1]
            code = 0
            with patch('sys.argv', args), patch.dict('sys.modules', {'transformers': transformers}), \
                    patch.object(BUDGET, 'load_queries', return_value=queries), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    BUDGET.main()
                except SystemExit as error:
                    code = error.code
            report = path / 'budget.json'
            return code, json.loads(report.read_text()) if report.exists() else None

    def test_service_uses_fixed_context_instead_of_local_defaults(self):
        """The observed 27,299-token failure fits the actual fixed service budget."""
        code, report = self.run_budget()
        self.assertEqual(code, 0)
        self.assertEqual((report['prompt_limit'], report['completion_limit']), (122880, 8192))
        self.assertEqual(report['effective_capacity'], 131072)
        self.assertEqual(report['overflow_queries'], 0)
        self.assertTrue(report['service_profile_hash'])

    def test_service_rejects_one_token_beyond_configured_context(self):
        """A large checkpoint capacity must not bypass a smaller serving context."""
        code, report = self.run_budget(tokens=122881)
        self.assertEqual((code, report['overflow_queries']), (2, 1))

    def test_smaller_architectural_capacity_is_respected(self):
        """The effective limit is also bounded by the checkpoint architecture."""
        code, report = self.run_budget(tokens=24577, capacity=32768)
        self.assertEqual((code, report['effective_capacity']), (2, 32768))

    def test_local_model_limits_are_unchanged(self):
        """Changing service inspection cannot silently enlarge local training budgets."""
        code, report = self.run_budget(service=False)
        self.assertEqual((code, report['prompt_limit'], report['completion_limit']), (2, 16384, 1024))
        self.assertIsNone(report['service_profile_hash'])

    def test_mismatched_model_and_revision_are_rejected(self):
        """A different service must not be measured with this model's tokenizer."""
        for override in ({'model': 'other/model'}, {'revision': 'a' * 40}):
            with self.subTest(override=override), self.assertRaisesRegex(ValueError, 'identities differ'):
                self.run_budget(overrides=override)

    def test_service_requires_explicit_context_and_completion_headroom(self):
        """Legacy missing contexts and zero headroom fail before tokenizer loading."""
        for override in ({'max_model_len': None}, {'max_model_len': 8192}):
            with self.subTest(override=override), self.assertRaisesRegex(ValueError, 'positive prompt headroom'):
                self.run_budget(overrides=override)

    def test_service_profile_and_experiment_options_cannot_be_mixed(self):
        """Ambiguous command-line conditions must fail instead of selecting a fallback."""
        self.assertEqual(self.run_budget(service=False, additional=['--service'])[0], 2)
        self.assertEqual(self.run_budget(additional=['--experiment', 'unused.json'])[0], 2)


if __name__ == '__main__':
    unittest.main()
