"""Replay historical R3 attempts offline; retain every original call and disagreement.

This analysis does not predict the new controller's early-stop behavior or issue
model requests. Run from the repository root on the retained Runpod volume.
"""
from collections import Counter
import copy
import json
from pathlib import Path
import subprocess
import time

from policy_rlaif.evidence import EVIDENCE_RECOVERY_VERSION, parse_output, recover_evidence
from policy_rlaif.experiment import load_inputs, load_queries
from policy_rlaif.io import read_jsonl, write_json, write_jsonl
from policy_rlaif.models.teacher import judgment_key
from policy_rlaif.pipeline import file_hash
from policy_rlaif.schemas import digest, validate_output


def main():
    """Write a new prediction file and audit summary; reject identity or field drift.

    Returns None. Raises ValueError/AssertionError for missing, duplicated, truncated,
    or mismatched source records. Existing output directories are never overwritten.
    """
    started = time.monotonic()
    source = Path('outputs/runpod-v1/teacher-validation-bootstrap.jsonl')
    destination = Path('outputs/prep-20261022-v1/r3-reparse-exact-text-v1')
    destination.mkdir(exist_ok=False)
    source_hash = file_hash(source)
    rows = read_jsonl(source)
    queries = {q.query_id: q for q in load_queries(Path('data/queries/validation/queries.jsonl'))}
    policy, taxonomy = load_inputs(Path('constitution/community_guidelines/policy.json'),
                                   Path('constitution/community_guidelines/taxonomy.json'))
    assert len(rows) == len(queries) == 1000
    assert len({row['query_id'] for row in rows}) == 1000
    assert {row['query_id'] for row in rows} == set(queries)
    repairs, accepted_repairs, field_changes = Counter(), Counter(), Counter()
    predictions = []
    for source_row in rows:
        row = copy.deepcopy(source_row)
        query = queries[row['query_id']]
        assert query.split == 'validation'
        assert row['query_hash'] == digest(query) and row['policy_hash'] == policy.content_hash
        assert not row['truncated'], 'Per-attempt finish reasons required for truncated source rows'
        assert len(row['raw_outputs']) == len(row['attempts']) in (1, 2)
        outputs, strict_outputs, attempts = [], [], []
        for raw, old_attempt in zip(row['raw_outputs'], row['attempts']):
            strict, strict_error = None, None
            try:
                strict = validate_output(raw, query, policy, taxonomy)
            except ValueError as failure:
                strict_error = str(failure)
            candidate, changes = recover_evidence(raw, query) if strict_error else (raw, [])
            repairs.update(change['action'] for change in changes)
            if changes:
                original = json.loads(raw)
                # Recovery is permitted to modify evidence spans only, including on failed attempts.
                for key in set(original) | set(candidate):
                    if key != 'evidence_spans' and original.get(key) != candidate.get(key):
                        field_changes[key] += 1
            parsed, error = None, None
            try:
                parsed, audit = parse_output(raw, query, policy, taxonomy)
                accepted_repairs.update(change['action'] for change in audit['evidence_repairs'])
            except ValueError as failure:
                error = str(failure)
            outputs.append(parsed)
            strict_outputs.append(strict)
            attempts.append({**old_attempt, 'source_error': old_attempt.get('error'),
                             'error': error, 'strict_error': strict_error,
                             'evidence_repairs': changes or None})
        agreed = outputs[0] is not None and (len(outputs) == 1 or outputs[1] is not None
                  and judgment_key(outputs[0]) == judgment_key(outputs[1]))
        row.update(parsed=outputs[-1].model_dump() if agreed else None,
                   source_error=row['error'], error=None if agreed else 'invalid_or_second_pass_disagreement',
                   attempts=attempts, second_pass_disagreement=len(outputs) == 2 and not agreed,
                   strict_valid_first_pass=strict_outputs[0] is not None,
                   evidence_recovery=EVIDENCE_RECOVERY_VERSION,
                   inference_source='offline_R3_fixed_attempt_reparse',
                   source_artifact_sha256=source_hash)
        predictions.append(row)
    assert not field_changes, 'Recovery changed fields beyond evidence'
    assert file_hash(source) == source_hash
    write_jsonl(destination / 'predictions.jsonl', predictions)
    before_valid = sum(bool(r['parsed']) and not r['error'] and not r['truncated'] for r in rows)
    after_valid = sum(bool(r['parsed']) and not r['error'] for r in predictions)
    report = {'source_path': str(source), 'source_sha256': source_hash,
              'reparse_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
              'recovery': EVIDENCE_RECOVERY_VERSION, 'queries': len(rows),
              'recorded_attempts_retained': sum(len(r['raw_outputs']) for r in rows),
              'before_valid': before_valid, 'after_valid': after_valid,
              'before_invalid_rate': 1-before_valid/len(rows), 'after_invalid_rate': 1-after_valid/len(rows),
              'repair_actions_all_attempts': dict(repairs), 'repair_actions_valid_attempts': dict(accepted_repairs),
              'changed_non_evidence_fields': dict(field_changes),
              'changed_decisions': field_changes['decision'], 'changed_categories': field_changes['category'],
              'changed_clause_sets': field_changes['policy_clause_ids'],
              'model_calls': 0, 'elapsed_seconds': time.monotonic()-started,
              'evaluation_role': 'development', 'independent_final_evaluation': False,
              'interpretation': 'All historical attempts and agreement requirements retained. The v4 controller may skip a historical second call after recovering the first; that unexecuted counterfactual is not scored here. Historical token/latency fields remain costs of the original calls, not this replay.'}
    write_json(destination / 'reparse_summary.json', report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
