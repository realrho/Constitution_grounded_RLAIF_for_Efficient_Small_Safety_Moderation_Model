"""Verify real two-update stop/resume artifacts; never infer success from exit alone."""
import json
import math
from pathlib import Path
from policy_rlaif.io import read_json, read_jsonl
from policy_rlaif.schemas import digest
from policy_rlaif.training.checkpoints import artifact_hashes, verify_checkpoint

reports = []
for arm in ['B2', 'B3_scalar', 'B3p_scalar_penalty', 'B4_rrd', 'B4_no_dynamic']:
    run = Path('outputs/development-v8-20261104-r1/training') / arm
    lock_hash = digest(read_json(run / 'training_lock.json'))
    for step in (1, 2):
        verify_checkpoint(run / f'checkpoint-{step}', lock_hash)
    metrics = read_jsonl(run / 'training_metrics.jsonl')
    assert [row['step'] for row in metrics] == [1, 2]
    assert all(math.isfinite(row['loss']) and math.isfinite(row['gradient_norm']) for row in metrics)
    assert any(row['gradient_norm'] > 0 for row in metrics)
    assert [row['start_step'] for row in read_jsonl(run / 'sessions.jsonl')] == [0, 1]
    assert (run / 'pause.json').is_file()
    assert read_json(run / 'completion.json')['final_files_sha256'] == artifact_hashes(run / 'final')
    reports.append({'arm': arm, 'steps': [1, 2], 'resume_start_step': 1,
                    'checkpoint_integrity': 'verified', 'nonzero_gradient': True})
print(json.dumps({'status': 'verified', 'arms': reports}, indent=2))
