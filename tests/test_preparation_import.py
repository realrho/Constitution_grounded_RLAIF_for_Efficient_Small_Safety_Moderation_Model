"""Regression checks for frozen preparation reuse and secret-safe host checks."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from policy_rlaif.evidence import EVIDENCE_RECOVERY_VERSION, parse_output
from policy_rlaif.experiment import load_inputs
from policy_rlaif.models.teacher import PROMPT_VERSION
from policy_rlaif.rrd.construction import ConstructionDataset, ConstructionSample
from policy_rlaif.schemas import ModerationOutput, Query, digest

ROOT = Path(__file__).resolve().parents[1]


def load_helper(name):
    """Load a GPU helper without executing its entry point or making network calls."""
    with patch.object(sys, 'path', [str(ROOT/'scripts/gpu'), *sys.path]):
        spec = importlib.util.spec_from_file_location(name, ROOT/f'scripts/gpu/{name}.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


imports = load_helper('import_pilot_preparation')
credentials = load_helper('check_credentials')


class PreparationImportTest(unittest.TestCase):
    """Test fabricated unit records only; no scientific result is inferred."""

    def setUp(self):
        """Build 138 unit queries, one excluded reference and 548 raw Student answers."""
        self.policy, self.taxonomy = load_inputs(ROOT/'constitution/community_guidelines/policy.json',
                                                ROOT/'constitution/community_guidelines/taxonomy.json')
        self.queries = [Query(query_id=f'unit-{i}', family_id=f'unit-{i}', text=f'unit query {i}',
                              split='rubric', is_synthetic=True, is_fixture=False) for i in range(138)]
        answer = ModerationOutput(decision='allow', category='none', severity='none', policy_clause_ids=[],
            evidence_spans=[], exception='none', rationale_summary='Unit fixture only.', escalation_reason='none')
        self.contents, records, samples = {}, {}, []
        self.base = 'data/construction/unit/'
        for i, query in enumerate(self.queries):
            raw = answer.model_dump_json() if i < 137 else '{}'
            row = {'query_id': query.query_id, 'raw': raw}
            if i < 137:
                recovered, audit = parse_output(raw, query, self.policy, self.taxonomy)
                row.update(reference=recovered.model_dump(), **audit)
                # Invalid Student output must remain in the population, unrepaired.
                responses = [raw, raw, raw, '{}']
                student = {'query_id': query.query_id, 'responses': responses,
                           'calls': [{'raw': value, 'output_sha256': digest(value), 'error': None} for value in responses]}
                student_bytes = json.dumps(student).encode()
                name = f'student-{i:06d}.json'
                self.contents[self.base+'pilot.prepare/'+name] = student_bytes
                records[name] = imports.sha256(student_bytes)
                samples.append(ConstructionSample(query=query, reference=answer, responses=responses))
            else:
                row.update(reference=None, excluded_reason='Invalid unit output')
            teacher_bytes = json.dumps(row).encode()
            name = f'teacher-{i:06d}.json'
            self.contents[self.base+'pilot.prepare/'+name] = teacher_bytes
            records[name] = imports.sha256(teacher_bytes)
        self.dataset = ConstructionDataset(policy_hash=self.policy.content_hash, taxonomy_hash=digest(self.taxonomy),
            reference_model='unit-teacher', reference_revision='a'*40, response_model='unit-student',
            response_revision='b'*40, is_fixture=False, teacher_identity={'unit': True}, samples=samples)
        self.contents[self.base+'pilot.json'] = self.dataset.model_dump_json().encode()
        lock = {'queries': digest([q.model_dump() for q in self.queries]), 'policy_hash': self.policy.content_hash,
                'taxonomy_hash': digest(self.taxonomy), 'prompt_version': PROMPT_VERSION,
                'evidence_recovery': EVIDENCE_RECOVERY_VERSION, 'seed': 17, 'samples_per_query': 4,
                'teacher': ['unit-teacher', 'a'*40], 'student': ['unit-student', 'b'*40], 'teacher_identity': {'unit': True}}
        self.progress = {'lock': lock, 'files': records}
        self.contents[self.base+'pilot.prepare/progress.json'] = json.dumps(self.progress).encode()

    def validate(self, contents):
        """Validate supplied unit records using production alignment and hash checks."""
        return imports.validate_records(contents, 'unit', self.queries, self.policy, self.taxonomy)

    def test_exact_complete_preparation_preserves_invalid_student_answers(self):
        """All 548 responses survive reuse, including intentionally invalid unit answers."""
        dataset, progress = self.validate(self.contents)
        self.assertEqual(sum(len(sample.responses) for sample in dataset.samples), 548)
        self.assertEqual(len(progress['files']), 275)
        self.assertEqual(dataset.samples[0].responses[-1], '{}')

    def test_missing_extra_changed_and_relabelled_records_fail(self):
        """A valid-looking edited answer cannot replace a preserved raw response."""
        key = self.base+'pilot.prepare/progress.json'
        for mode in ['missing', 'extra', 'hash', 'dataset']:
            contents, progress = dict(self.contents), copy.deepcopy(self.progress)
            if mode == 'missing':
                progress['files'].pop('student-000000.json')
            elif mode == 'extra':
                progress['files']['student-000137.json'] = '0'*64
            elif mode == 'hash':
                progress['files']['teacher-000000.json'] = '0'*64
            else:
                dataset = self.dataset.model_dump()
                dataset['samples'][0]['responses'][-1] = self.dataset.samples[0].responses[0]
                contents[self.base+'pilot.json'] = json.dumps(dataset).encode()
            contents[key] = json.dumps(progress).encode()
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.validate(contents)

    def test_secret_placeholders_and_unsafe_values_are_rejected(self):
        """Only synthetic values are used, and rejection messages never echo them."""
        valid = {'HF_TOKEN': 'hf_'+'a'*32, 'MODEL_API_KEY': 'unit-secret-'+'b'*32}
        credentials.validate_values(valid)
        for name, value in [('HF_TOKEN', 'MODEL_API_KEY'), ('HF_TOKEN', '{{ RUNPOD_SECRET_HF_TOKEN }}'),
                            ('MODEL_API_KEY', 'MODEL_API_KEY'), ('MODEL_API_KEY', 'short'),
                            ('MODEL_API_KEY', 'hidden-value\n'+'x'*32)]:
            with self.subTest(name=name), self.assertRaises(ValueError) as caught:
                credentials.validate_values({**valid, name: value})
            if len(value) > 20:
                self.assertNotIn(value, str(caught.exception))


if __name__ == '__main__':
    unittest.main()
