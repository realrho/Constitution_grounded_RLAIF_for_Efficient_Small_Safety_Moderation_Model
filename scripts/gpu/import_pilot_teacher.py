"""Import an approved, hash-bound Teacher stage into a new transport continuation.

No model is called. Original records and the parent archive remain unchanged;
only a new preparation lock's approved transport/path fields are rebased.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile

from policy_rlaif.experiment import load_inputs, load_queries
from policy_rlaif.io import read_json, write_json
from policy_rlaif.models.service import ServiceConfig
from policy_rlaif.models.teacher import PROMPT_VERSION
from policy_rlaif.evidence import EVIDENCE_RECOVERY_VERSION, parse_output
from policy_rlaif.schemas import digest, validate_output

ROOT = Path(__file__).resolve().parents[2]
AUTHORIZATION = ROOT / 'drafts/rrd-candidate-v8/continuation_authorization_20261103.json'


def sha256(data: bytes) -> str:
    """Return the SHA-256 identity of supplied bytes without normalization."""
    return hashlib.sha256(data).hexdigest()


def read_archive(path: Path, expected_hash: str, *,
                 manifest_name: str = 'operator/B-evidence-manifest.json') -> dict[str, bytes]:
    """Validate exact regular members and their manifest before any extraction.

    Args: path is the approved parent TGZ; expected_hash is owner-bound metadata;
        manifest_name identifies the exact recorded member manifest.
    Returns member bytes. Raises ValueError on drift, links, unsafe/duplicate paths
    or oversized contents. Nothing from the archive is executed or extracted here.
    """
    with path.open('rb') as handle:
        if hashlib.file_digest(handle, 'sha256').hexdigest() != expected_hash:
            raise ValueError('parent archive hash differs from authorization')
    contents, total = {}, 0
    with tarfile.open(path) as source:
        for member in source:
            name = PurePosixPath(member.name)
            total += member.size
            if (not member.isfile() or name.is_absolute() or '..' in name.parts
                    or '\\' in member.name or ':' in member.name or member.name in contents
                    or member.size > 64 * 1024**2 or total > 512 * 1024**2):
                raise ValueError('unsafe or oversized parent archive member')
            contents[member.name] = source.extractfile(member).read()
    manifest = json.loads(contents[manifest_name])
    if set(contents) != set(manifest['files_sha256']) | {manifest_name}:
        raise ValueError('parent member set differs from the evidence manifest')
    for name, expected in manifest['files_sha256'].items():
        if sha256(contents[name]) != expected:
            raise ValueError(f'parent member hash mismatch: {name}')
    return contents


def rebase_lock(parent: dict, teacher: dict, student: dict, identity_path: str,
                student_url: str) -> dict:
    """Permit only a relocated Teacher identity path and the approved Student URL.

    Returns a copy of the parent lock. Raises ValueError for any scientific,
    authentication, scheduling or other transport change; parent is never edited.
    """
    expected_teacher = dict(parent['teacher_config'], server_identity_path=identity_path)
    expected_student = dict(parent['student_config'], base_url=student_url)
    if teacher != expected_teacher or student != expected_student:
        raise ValueError('continuation changes more than the approved transport/path fields')
    result = copy.deepcopy(parent)
    result.update(teacher_config=teacher, student_config=student)
    return result


def import_teacher(archive: Path, run: Path, *, check_only: bool = False) -> dict:
    """Validate the approved parent against current inputs and import its Teacher files.

    Args: archive is the exact failed B archive; run is a fresh materialized pilot
        directory; check_only validates without writing. Returns provenance report.
    Raises on approval/hash/configuration/answer drift or an existing destination.
    Teacher generation and ordinary resume are not invoked by this function.
    """
    approval = read_json(AUTHORIZATION)
    if approval['status'] != 'approved_transport_continuation':
        raise ValueError('transport continuation is not approved')
    run = run.resolve()
    if run.parent != (ROOT/'outputs').resolve() or run.name == approval['parent_run_id']:
        raise ValueError('continuation must use a new outputs/RUN_ID directory')
    for name, expected in approval['implementation_sha256'].items():
        if sha256((ROOT/name).read_bytes()) != expected:
            raise ValueError(f'approved continuation implementation changed: {name}')
    changed = subprocess.check_output(['git','-C',str(ROOT),'diff','--name-only',
        approval['parent_source_commit'],'--','src','scripts','configs','constitution','data'],text=True).splitlines()
    forbidden = [name for name in changed if Path(name).suffix != '.md'
                 and name not in approval['implementation_sha256']]
    if forbidden:
        raise ValueError(f'scientific source differs from the parent: {forbidden}')
    contents = read_archive(archive, approval['parent_archive_sha256'])
    parent_id = approval['parent_run_id']
    prefix = f'outputs/{parent_id}/'
    prepared = f'data/construction/{parent_id}/pilot.prepare/'
    operator = json.loads(contents['operator/B-operator-report.json'])
    if (operator['source_commit'] != approval['parent_source_commit'] or not operator['source_clean']
            or operator['exit_code'] != 1 or operator['setup_exit'] != 0):
        raise ValueError('parent execution identity differs from the approved failed run')
    diagnostics = json.loads(contents[prefix+'pilot_diagnostics.json'])
    if (diagnostics['status'] != 'accepted' or diagnostics['coverage']['missing_categories']
            or diagnostics['replacement_rows']['accepted'] != 10):
        raise ValueError('parent did not pass all coverage and route checks')
    for name in ['build_pool.jsonl','replacements.jsonl','expected_routes.jsonl']:
        if (run/'inputs'/name).read_bytes() != contents[prefix+'inputs/'+name]:
            raise ValueError(f'continuation input changed: {name}')
    queries = load_queries(run/'inputs/build_pool.jsonl')
    policy, taxonomy = load_inputs(ROOT/'constitution/community_guidelines/policy.json',
                                   ROOT/'constitution/community_guidelines/taxonomy.json')
    progress = json.loads(contents[prepared+'progress.json'])
    lock = progress['lock']
    expected = {'queries':digest([query.model_dump() for query in queries]),
                'policy_hash':policy.content_hash,'taxonomy_hash':digest(taxonomy),
                'prompt_version':PROMPT_VERSION,'evidence_recovery':EVIDENCE_RECOVERY_VERSION,
                'seed':17,'samples_per_query':4}
    if any(lock[key] != value for key,value in expected.items()) or len(queries) != 138:
        raise ValueError('parent preparation identity does not match current inputs')
    names = {f'teacher-{index:06d}.json' for index in range(len(queries))}
    if set(progress['files']) != names:
        raise ValueError('parent must have all 138 Teacher records and no Student records')
    valid = 0
    for index, query in enumerate(queries):
        name = f'teacher-{index:06d}.json'
        if sha256(contents[prepared+name]) != progress['files'][name]:
            raise ValueError('parent Teacher intermediate changed')
        row = json.loads(contents[prepared+name])
        if row['query_id'] != query.query_id:
            raise ValueError('parent query identity changed')
        try:
            recovered, audit = parse_output(row['raw'], query, policy, taxonomy)
        except ValueError:
            if row.get('reference') is not None or not row.get('excluded_reason'):
                raise ValueError('parent exclusion differs from current parsing')
        else:
            if recovered != validate_output(row['reference'],query,policy,taxonomy):
                raise ValueError('parent answer differs from declared recovery')
            if any(row.get(key) != value for key,value in audit.items()):
                raise ValueError('parent recovery audit changed')
            valid += 1
    if valid != 137:
        raise ValueError('parent accepted/excluded count differs from the approved records')
    teacher = ServiceConfig.model_validate(read_json(run/'teacher-service.json')).model_dump()
    student = ServiceConfig.model_validate(read_json(run/'student-service.json')).model_dump()
    new_lock = rebase_lock(lock,teacher,student,str(run/'teacher-prepare-identity.json'),approval['student_base_url'])
    old_settings = json.loads(contents[prefix+'pilot_run_lock.json'])['settings']
    settings = json.loads((run/'run_settings.json').read_text().splitlines()[-1])
    for key,value in old_settings.items():
        target = approval['student_port'] if key == 'student_port' else value
        if key not in {'run_id','source_commit'} and settings.get(key) != target:
            raise ValueError(f'continuation changes parent setting: {key}')
    intermediate = ROOT/'data/construction'/run.name/'pilot.prepare'
    if intermediate.exists() or (run/'teacher_import.json').exists():
        raise ValueError('Teacher import is write-once; use a new continuation directory')
    report = {'schema_version':'teacher-transport-continuation-v1','parent_run_id':parent_id,
        'parent_source_commit':approval['parent_source_commit'],'source_commit':settings['source_commit'],
        'parent_archive_sha256':approval['parent_archive_sha256'],'parent_members_verified':len(contents),
        'authorization_sha256':sha256(AUTHORIZATION.read_bytes()),'teacher_records_reused':138,
        'valid_references':valid,'excluded_references':138-valid,'new_teacher_reference_calls':0,
        'parent_progress_sha256':sha256(contents[prepared+'progress.json']),
        'parent_lock_hash':digest(lock),'continuation_lock_hash':digest(new_lock),
        'changes':{'teacher_config.server_identity_path':{'before':lock['teacher_config']['server_identity_path'],
                    'after':teacher['server_identity_path']},'student_config.base_url':{
                    'before':lock['student_config']['base_url'],'after':student['base_url']}},
        'teacher_record_sha256':progress['files']}
    if check_only:
        return report
    # Validate everything before creating the new ledger; originals remain inside the parent TGZ.
    intermediate.mkdir(parents=True)
    for name in sorted(names):
        (intermediate/name).write_bytes(contents[prepared+name])
    write_json(intermediate/'progress.json',{'lock':new_lock,'files':progress['files']})
    (run/'parent-progress.json').write_bytes(contents[prepared+'progress.json'])
    (run/'parent-pilot-run-lock.json').write_bytes(contents[prefix+'pilot_run_lock.json'])
    (run/'parent-pilot-diagnostics.json').write_bytes(contents[prefix+'pilot_diagnostics.json'])
    (run/'teacher-prepare-identity.json').write_bytes(contents[prefix+'teacher-prepare-identity.json'])
    (run/'teacher-prepare-identity.startup.log').write_bytes(contents[prefix+'teacher-prepare-identity.startup.log'])
    shutil.copyfile(archive,run/'parent-evidence.tgz')
    write_json(run/'teacher_import.json',report)
    return report


def main() -> None:
    """Import or validate the exact owner-approved parent without calling any model."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--run-dir',type=Path,required=True)
    parser.add_argument('--check-only',action='store_true')
    args = parser.parse_args()
    report = import_teacher(args.archive,args.run_dir,check_only=args.check_only)
    print(json.dumps({key:value for key,value in report.items() if key != 'teacher_record_sha256'},indent=2))


if __name__ == '__main__':
    main()
