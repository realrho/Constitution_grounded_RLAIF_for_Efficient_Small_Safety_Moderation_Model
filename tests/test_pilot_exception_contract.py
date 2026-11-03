"""Offline v8 regressions: preserve historical failure and require exact exceptions."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from diagnose_rrd_pilot import GATE_VERSION, route_checks, validate_routes
from build_rrd_pilot_inputs import approval_errors


class ExceptionContractTest(unittest.TestCase):
    """Synthetic/offline checks never count as a fresh successful GPU attempt."""

    def setUp(self):
        """Load published observations as fixed regression evidence, not Gold labels."""
        self.diagnostics = json.loads((ROOT / 'results/public/rrd-v7-a-20261101/pilot_diagnostics.json').read_text())
        self.taxonomy = json.loads((ROOT / 'constitution/community_guidelines/taxonomy.json').read_text())
        self.packet = ROOT / 'drafts/rrd-candidate-v8'
        self.manifest = json.loads((self.packet / 'candidate_manifest.json').read_text())
        self.routes = [dict(query_id=row['query_id'], candidate_key=row['candidate_key'],
                            proposed_decision=row['proposed']['decision'], proposed_category=row['proposed']['category'],
                            proposed_clause=row['proposed']['clause'], gate_version=GATE_VERSION,
                            proposed_exception=self.manifest['gate_revision']['expected_exceptions'][row['candidate_key']])
                       for row in self.diagnostics['rows']]

    def test_historical_failure_is_not_rewritten_by_the_new_contract(self):
        """The same saved observation distinguishes legacy and v8 software behavior."""
        for route, row in zip(self.routes, self.diagnostics['rows']):
            self.assertTrue(all(route_checks(route, row['observed']).values()))
            legacy = {k: v for k, v in route.items() if k not in {'gate_version', 'proposed_exception'}}
            self.assertEqual(all(route_checks(legacy, row['observed']).values()), row['accepted'])
        self.assertEqual(self.diagnostics['status'], 'blocked')

    def test_wrong_none_and_wrong_named_exception_are_rejected(self):
        """Benign allow needs none; the classroom allow needs educational exactly."""
        for key in ['civic-allow-registration', 'ip-allow-public-domain']:
            index = next(i for i, row in enumerate(self.routes) if row['candidate_key'] == key)
            route, observed = self.routes[index], self.diagnostics['rows'][index]['observed']
            for value in self.taxonomy['exceptions']:
                with self.subTest(key=key, exception=value):
                    checks = route_checks(route, {**observed, 'exception': value})
                    self.assertEqual(all(checks.values()), value == route['proposed_exception'])

    def test_other_route_predicates_remain_required(self):
        """A correct exception cannot rescue a wrong decision, category or clause."""
        route, observed = self.routes[-2], self.diagnostics['rows'][-2]['observed']
        for change in [{'decision': 'block'}, {'category': 'none'}, {'policy_clause_ids': []}]:
            self.assertFalse(all(route_checks(route, {**observed, **change}).values()))

    def test_incomplete_or_mixed_gate_contract_fails_closed(self):
        """Removing a new field must never silently downgrade one row to legacy."""
        validate_routes(self.routes, self.taxonomy)
        cases = [[], self.routes + [self.routes[0]]]
        for field, value in [('gate_version', 'unknown'), ('gate_version', None),
                             ('proposed_exception', None), ('proposed_exception', 'invented')]:
            rows = copy.deepcopy(self.routes)
            rows[0][field] = value
            cases.append(rows)
        rows = copy.deepcopy(self.routes)
        rows[0]['proposed_exception'] = 'educational'
        cases.append(rows)
        for rows in cases:
            with self.assertRaises(ValueError):
                validate_routes(rows, self.taxonomy)

    def test_cli_passes_routes_but_still_blocks_missing_categories(self):
        """Offline replay exercises complete CLI/ledger checks and unchanged coverage."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'pilot.prepare').mkdir()
            ledger = {}
            for i, row in enumerate(self.diagnostics['rows']):
                name = f'teacher-{i:06d}.json'
                payload = json.dumps({'query_id': row['query_id'], 'reference': row['observed']}).encode()
                (root / 'pilot.prepare' / name).write_bytes(payload)
                ledger[name] = hashlib.sha256(payload).hexdigest()
            (root / 'pilot.prepare/progress.json').write_text(json.dumps({'files': ledger}))
            for name, rows in [('queries', [{'query_id': r['query_id']} for r in self.routes]), ('routes', self.routes)]:
                (root / f'{name}.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
            command = [sys.executable, str(ROOT / 'scripts/diagnose_rrd_pilot.py'), '--queries', str(root / 'queries.jsonl'),
                       '--prepare-out', str(root / 'pilot.json'), '--expected-routes', str(root / 'routes.jsonl')]
            for coverage, expected in [(False, 0), (True, 3)]:
                out = root / f'diagnosis-{coverage}.json'
                args = command + ['--out', str(out)] + (['--require-coverage'] if coverage else [])
                result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                report = json.loads(out.read_text())
                self.assertEqual(report['replacement_rows']['accepted'], 10)
                self.assertEqual(report['coverage']['observed_count'], 3)

    def test_materialized_queries_remain_unlabeled_and_identical(self):
        """Only post-hoc route artifacts carry the approved exception expectations."""
        with tempfile.TemporaryDirectory() as tmp:
            command = [sys.executable, str(ROOT / 'scripts/build_rrd_pilot_inputs.py'), '--run-id', 'test-v8', '--out-root', tmp]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            inputs = Path(tmp) / 'test-v8/inputs'
            routes = [json.loads(line) for line in (inputs / 'expected_routes.jsonl').read_text().splitlines()]
            self.assertEqual(len(routes), 10)
            self.assertTrue(all(r['gate_version'] == GATE_VERSION for r in routes))
            old = [json.loads(line)['query'] for line in (ROOT / 'drafts/rrd-candidate-v7/replacements.jsonl').read_text().splitlines() if '"query":' in line]
            self.assertEqual([json.loads(line) for line in (inputs / 'replacements.jsonl').read_text().splitlines()], old)
            for name, count in [('replacements.jsonl', 10), ('build_pool.jsonl', 138)]:
                rows = [json.loads(line) for line in (inputs / name).read_text().splitlines()]
                self.assertEqual(len(rows), count)
                self.assertTrue(all(set(row) == set(old[0]) for row in rows))
                self.assertFalse(any('exception' in row or 'proposed_exception' in row for row in rows))

    def test_gate_and_materializer_source_are_bound_to_approval(self):
        """Changed scientific control code requires new approval before materialization."""
        approval = json.loads((self.packet / 'approval.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in [*approval['bound_sha256'], 'configs/protocol.json']:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)
            packet = root / 'drafts/rrd-candidate-v8'
            self.assertEqual(approval_errors(packet, self.manifest, approval, root), [])
            for name in ['scripts/diagnose_rrd_pilot.py', 'scripts/build_rrd_pilot_inputs.py']:
                original = (root / name).read_bytes()
                (root / name).write_bytes(original + b'\n# drift\n')
                self.assertTrue(any('approved file changed' in e for e in approval_errors(packet, self.manifest, approval, root)))
                (root / name).write_bytes(original)

    def test_reproduction_preserves_v7_bytes_without_creating_approval(self):
        """The new contract and metadata correction are reproducible, not new queries."""
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/build_rrd_candidate_amendment.py'),
                                     '--version', 'rrd-candidate-v8', '--out-dir', tmp], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ['candidate_manifest.json', 'replacements.jsonl', 'proposed_rrd_queries.jsonl']:
                self.assertEqual((Path(tmp) / name).read_bytes(), (self.packet / name).read_bytes())
            for name in ['replacements.jsonl', 'proposed_rrd_queries.jsonl']:
                self.assertEqual((self.packet / name).read_bytes(), (ROOT / 'drafts/rrd-candidate-v7' / name).read_bytes())
            self.assertFalse((Path(tmp) / 'approval.json').exists())
            rejected = subprocess.run([sys.executable, str(ROOT / 'scripts/build_rrd_pilot_inputs.py'),
                                       '--candidate-dir', tmp, '--run-id', 'unapproved-v8', '--out-root', str(Path(tmp) / 'runs')],
                                      cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(rejected.returncode, 2)
            self.assertFalse((Path(tmp) / 'runs').exists())


if __name__ == '__main__':
    unittest.main()
