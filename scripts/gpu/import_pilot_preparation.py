"""Reuse the approved complete preparation without generating or repairing answers."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess

from import_pilot_teacher import read_archive, sha256
from runtime_profiles import LOCK_SOURCES
from policy_rlaif.evidence import EVIDENCE_RECOVERY_VERSION, parse_output
from policy_rlaif.experiment import load_inputs, load_queries
from policy_rlaif.io import read_json, write_json
from policy_rlaif.models.service import ServiceConfig
from policy_rlaif.models.teacher import PROMPT_VERSION
from policy_rlaif.rrd.construction import ConstructionDataset, ConstructionSample, validate_dataset
from policy_rlaif.schemas import digest, validate_output

ROOT = Path(__file__).resolve().parents[2]
AUTHORIZATION = ROOT / 'drafts/rrd-candidate-v8/batch_limit_continuation_authorization_20261104.json'


def validate_records(contents: dict[str, bytes], parent_id: str, queries: list,
                     policy, taxonomy) -> tuple[ConstructionDataset, dict]:
    """Match the frozen dataset to every Teacher and Student intermediate.

    Returns the validated dataset and preparation progress. Raises ValueError on
    missing/extra records, changed references, sampling, query or raw-answer drift.
    Invalid Student answers remain in the score population; no answer is repaired.
    """
    base = f'data/construction/{parent_id}/'
    progress = json.loads(contents[base+'pilot.prepare/progress.json'])
    lock = progress['lock']
    expected = {'queries': digest([query.model_dump() for query in queries]),
                'policy_hash': policy.content_hash, 'taxonomy_hash': digest(taxonomy),
                'prompt_version': PROMPT_VERSION, 'evidence_recovery': EVIDENCE_RECOVERY_VERSION,
                'seed': 17, 'samples_per_query': 4}
    if len(queries) != 138 or any(lock[key] != value for key, value in expected.items()):
        raise ValueError('parent preparation identity differs from current inputs')
    dataset = ConstructionDataset.model_validate_json(contents[base+'pilot.json'])
    validate_dataset(dataset, policy, taxonomy, [])
    if (dataset.is_fixture or dataset.teacher_identity != lock['teacher_identity']
            or [dataset.reference_model, dataset.reference_revision] != lock['teacher']
            or [dataset.response_model, dataset.response_revision] != lock['student']):
        raise ValueError('dataset model identity differs from preparation')
    expected_names, samples = set(), []
    for index, query in enumerate(queries):
        name = f'teacher-{index:06d}.json'
        expected_names.add(name)
        row = json.loads(contents[base+'pilot.prepare/'+name])
        if row['query_id'] != query.query_id:
            raise ValueError('Teacher query identity changed')
        try:
            recovered, audit = parse_output(row['raw'], query, policy, taxonomy)
        except ValueError:
            if row.get('reference') is not None or not row.get('excluded_reason'):
                raise ValueError('Teacher exclusion changed')
            continue
        if (recovered != validate_output(row['reference'], query, policy, taxonomy)
                or any(row.get(key) != value for key, value in audit.items())):
            raise ValueError('Teacher reference or recovery evidence changed')
        student_name = f'student-{index:06d}.json'
        expected_names.add(student_name)
        student = json.loads(contents[base+'pilot.prepare/'+student_name])
        if student['query_id'] != query.query_id or len(student['responses']) != 4:
            raise ValueError('Student query or response count changed')
        for call in student['calls']:
            if digest(call['raw']) != call['output_sha256']:
                raise ValueError('Student attempt output hash changed')
        accepted = [call['raw'] for call in student['calls'] if call.get('error') is None]
        if accepted != student['responses']:
            raise ValueError('Student responses differ from successful recorded attempts')
        samples.append(ConstructionSample(query=query, reference=recovered,
                                          responses=student['responses']).model_dump())
    if len(samples) != 137 or [sample.model_dump() for sample in dataset.samples] != samples:
        raise ValueError('complete dataset differs from the 137 references and 548 raw responses')
    if set(progress['files']) != expected_names:
        raise ValueError('missing or extra preparation records')
    for name, expected_hash in progress['files'].items():
        if sha256(contents[base+'pilot.prepare/'+name]) != expected_hash:
            raise ValueError('preparation intermediate hash changed')
    return dataset, progress


def import_preparation(archive: Path, run: Path, *, check_only: bool = False) -> dict:
    """Validate the authorized archive and copy completed preparation byte-for-byte.

    Args: archive is the approved TGZ; run contains newly built inputs/profiles;
        check_only performs every check without writing. Returns provenance report.
    Raises on source/settings/hash drift or existing destinations. Parent caches,
    failed RRD work and raw attempts remain preserved in the copied parent archive.
    """
    approval = read_json(AUTHORIZATION)
    if approval['status'] != 'approved_rrd_response_contract_continuation':
        raise ValueError('RRD response-contract continuation is not approved')
    run = run.resolve()
    if run.parent != (ROOT/'outputs').resolve() or run.name == approval['parent_run_id']:
        raise ValueError('use a fresh outputs/RUN_ID')
    for name, expected in approval['implementation_sha256'].items():
        if sha256((ROOT/name).read_bytes()) != expected:
            raise ValueError(f'authorized implementation changed: {name}')
    changed = subprocess.check_output(['git', '-C', str(ROOT), 'diff', '--name-only',
        approval['parent_source_commit'], '--', 'src', 'scripts', 'configs', 'constitution', 'data'], text=True).splitlines()
    if any(Path(name).suffix != '.md' and name not in approval['implementation_sha256'] for name in changed):
        raise ValueError('unapproved scientific source change since the parent')
    contents = read_archive(archive, approval['parent_archive_sha256'],
                            manifest_name='operator/evidence-manifest.json')
    parent = approval['parent_run_id']
    prefix = f'outputs/{parent}/'
    operator = json.loads(contents['operator/operator-report.json'])
    if (operator['source_commit'] != approval['parent_source_commit'] or not operator['source_clean']
            or operator['exit_code'] != 2 or operator['setup_exit'] != 0):
        raise ValueError('parent execution identity changed')
    parent_run_lock = json.loads(contents[prefix+'pilot_run_lock.json'])
    for name in LOCK_SOURCES:
        matches = [value for path, value in parent_run_lock['files_sha256'].items()
                   if path.endswith('/repository/'+name)]
        if matches != [sha256((ROOT/name).read_bytes())]:
            raise ValueError(f'protected scientific input changed: {name}')
    for name in ['build_pool.jsonl', 'replacements.jsonl', 'expected_routes.jsonl']:
        if (run/'inputs'/name).read_bytes() != contents[prefix+'inputs/'+name]:
            raise ValueError(f'continuation input changed: {name}')
    queries = load_queries(run/'inputs/build_pool.jsonl')
    policy, taxonomy = load_inputs(ROOT/'constitution/community_guidelines/policy.json',
                                   ROOT/'constitution/community_guidelines/taxonomy.json')
    dataset, progress = validate_records(contents, parent, queries, policy, taxonomy)
    for role in ['teacher', 'student']:
        current = ServiceConfig.model_validate(read_json(run/f'{role}-service.json')).model_dump()
        previous = dict(progress['lock'][f'{role}_config'])
        if role == 'teacher':
            previous['server_identity_path'] = str(run/'teacher-prepare-identity.json')
        if current != previous:
            raise ValueError(f'{role} profile differs beyond relocated identity path')
    settings = json.loads((run/'run_settings.json').read_text().splitlines()[-1])
    for key, value in parent_run_lock['settings'].items():
        if key not in {'run_id', 'source_commit'} and settings.get(key) != value:
            raise ValueError(f'parent setting changed: {key}')
    destination = ROOT/'data/construction'/run.name
    if destination.exists() or (run/'preparation_import.json').exists():
        raise ValueError('preparation import is write-once')
    report = {'schema_version': 'complete-preparation-import-v1', 'parent_run_id': parent,
              'parent_archive_sha256': approval['parent_archive_sha256'],
              'parent_source_commit': approval['parent_source_commit'], 'source_commit': settings['source_commit'],
              'authorization_sha256': sha256(AUTHORIZATION.read_bytes()), 'members_verified': len(contents),
              'teacher_records_reused': 138, 'valid_references': len(dataset.samples),
              'student_responses_reused': sum(len(sample.responses) for sample in dataset.samples),
              'new_teacher_reference_calls': 0, 'new_student_calls': 0,
              'dataset_sha256': sha256(contents[f'data/construction/{parent}/pilot.json']),
              'preparation_record_sha256': progress['files'],
              'lock_handling': 'Original preparation lock preserved; no generation resume is invoked.',
              'rrd_handling': 'New response contract starts a new bank; no failed RRD decisions are reused.'}
    if check_only:
        return report
    destination.mkdir(parents=True)
    (destination/'pilot.prepare').mkdir()
    base = f'data/construction/{parent}/'
    for name in ['pilot.json', 'pilot.prepare/progress.json'] + ['pilot.prepare/'+name for name in progress['files']]:
        (destination/name).write_bytes(contents[base+name])
    for name in ['teacher-prepare-identity.json', 'teacher-prepare-identity.startup.log']:
        (run/name).write_bytes(contents[prefix+name])
    shutil.copyfile(archive, run/'parent-evidence.tgz')
    write_json(run/'preparation_import.json', report)
    return report


def main() -> None:
    """Validate or import the complete preparation without any model access."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    report = import_preparation(args.archive, args.run_dir, check_only=args.check_only)
    print(json.dumps({key: value for key, value in report.items() if key != 'preparation_record_sha256'}, indent=2))


if __name__ == '__main__':
    main()
