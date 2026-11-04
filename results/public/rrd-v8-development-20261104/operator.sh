#!/usr/bin/env bash
# Execute the approved development sequence once; every failed command stops it.
set -euo pipefail
set +x
unset PYTHONPATH
operator=/workspace/rrd-v8-development-20261104-r1
cd "$operator/repository"
ROOT=$PWD
PY=/workspace/rrd-v8-20261103-r1/repository/.venv/bin/python
export HF_HOME=/workspace/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export VLLM_API_KEY="$MODEL_API_KEY"
VLLM_VENV=/workspace/vllm-0.18.1
run=outputs/development-v8-20261104-r1
bank=artifacts/rrd/releases/rrd-v8-description-v1/rubric_bank.json
policy=constitution/community_guidelines/policy.json
taxonomy=constitution/community_guidelines/taxonomy.json
client() { PYTHONPATH="$ROOT/src" "$PY" "$@"; }
cli() { client -m policy_rlaif.cli "$@"; }
stage() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" | tee -a "$run/stages.txt"; }
SERVER_PID=""
SAMPLER_PID=""
stop_teacher() {
  [[ -n "$SERVER_PID" ]] || return 0
  kill -TERM -- "-$SERVER_PID" 2>/dev/null || true
  for _ in $(seq 1 30); do kill -0 -- "-$SERVER_PID" 2>/dev/null || break; sleep 1; done
  kill -KILL -- "-$SERVER_PID" 2>/dev/null || true
  SERVER_PID=""
  sleep 5
}
finish() {
  local status=$?
  trap - EXIT
  stop_teacher
  [[ -z "$SAMPLER_PID" ]] || kill "$SAMPLER_PID" 2>/dev/null || true
  printf '%s\n' "$status" > "$operator/execution.exit"
  date -u +%Y-%m-%dT%H:%M:%SZ > "$operator/execution-ended.txt"
  nvidia-smi > "$run/logs/nvidia-smi-final.txt"
  exit "$status"
}
trap finish EXIT
trap 'exit 124' TERM INT
test "$(cat "$operator/prepare.exit")" = 0
test -z "$(git status --porcelain)"
test ! -e "$run/stages.txt"
mkdir -p "$run/logs" "$run/validation"
stage budget
client - <<'PY'
import hashlib,json
from pathlib import Path
p=Path('outputs/development-v8-20261104-r1/inputs')
s=json.loads((p/'selection.json').read_text())
assert s['count']==32 and s['references_generated']==0
assert hashlib.sha256((p/'queries.jsonl').read_bytes()).hexdigest()==s['queries_sha256']
used=int(Path('/workspace/rrd-v8-development-20261104-r1/volume-used-bytes.txt').read_text().split()[0])
assert 300_000_000_000-used >= 120*2**30, 'Insufficient quota headroom'
PY
client scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --rubrics "$bank" --queries data/queries/validation/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" --out "$run/validation/budget.json" > "$run/logs/validation-budget.log" 2>&1
client scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --rubrics "$bank" --queries "$run/inputs/queries.jsonl" --constitution "$policy" --taxonomy "$taxonomy" --out "$run/inputs/budget.json" > "$run/logs/smoke-budget.log" 2>&1
client scripts/gpu/runtime_profiles.py --run-dir "$run" --teacher-concurrency 4 > "$run/runtime_profiles.json"
client scripts/gpu/check_server_ports.py 8000
nvidia-smi --query-gpu=timestamp,name,memory.used,utilization.gpu --format=csv -l 5 > "$run/logs/gpu-memory.csv" &
SAMPLER_PID=$!
stage teacher_start
snapshot="$HF_HOME/hub/models--Qwen--Qwen3.8-27B/snapshots/1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0"
command=("$VLLM_VENV/bin/vllm" serve "$snapshot" --served-model-name Qwen/Qwen3.8-27B --tokenizer Qwen/Qwen3.8-27B
 --gdn-prefill-backend triton --revision 1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0 --tokenizer-revision 1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0
 --dtype bfloat16 --quantization fp8 --kv-cache-dtype auto --max-model-len 131072 --gpu-memory-utilization 0.92
 --max-num-seqs 4 --max-num-batched-tokens 8192 --language-model-only --no-enable-prefix-caching --enforce-eager --host 127.0.0.1 --port 8000)
printf '%q ' "${command[@]}" > "$run/logs/teacher.command.txt"
printf '\n' >> "$run/logs/teacher.command.txt"
PATH="$VLLM_VENV/bin:$PATH" setsid nohup "${command[@]}" > "$run/logs/teacher.log" 2>&1 < /dev/null &
SERVER_PID=$!
printf '{"pid":%d}\n' "$SERVER_PID" > "$run/logs/teacher.process.json"
client scripts/gpu/wait_for_server.py --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.8-27B --pid "$SERVER_PID" --timeout 2400
sleep 5
client scripts/record_teacher_server.py --profile "$run/teacher-service.json" --process "$run/logs/teacher.process.json" --log "$run/logs/teacher.log" --snapshot "$snapshot" --out "$run/teacher-prepare-identity.json"
stage validation_inference
cli infer --kind teacher --service "$run/teacher-service.json" --rubrics "$bank" --queries data/queries/validation/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" --out "$run/validation/predictions.jsonl" > "$run/logs/validation-inference.log" 2>&1
stage validation_score
cli score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions "$run/validation/predictions.jsonl" --constitution "$policy" --taxonomy "$taxonomy" --out "$run/validation/score.json" > "$run/logs/validation-score.log" 2>&1
stage smoke_references
refs=data/references/development-v8-20261104-r1
cli reference-generate --queries "$run/inputs/queries.jsonl" --constitution "$policy" --taxonomy "$taxonomy" --rubrics "$bank" --teacher "$run/teacher-service.json" --out "$refs" > "$run/logs/references.log" 2>&1
client - <<'PY'
from pathlib import Path
from policy_rlaif.io import read_jsonl
p=Path('data/references/development-v8-20261104-r1')
refs=read_jsonl(p/'references.jsonl')
assert len(refs)==32, 'Keep hard cases and stop; do not replace selected queries'
assert len({r['query']['query_id'] for r in refs})==32
assert {r['query']['query_id'] for r in refs}=={r['query_id'] for r in read_jsonl(Path('outputs/development-v8-20261104-r1/inputs/queries.jsonl'))}
PY
stop_teacher
stage training_preflight
client scripts/preflight.py --stage sft --require-ready > "$run/logs/training-preflight.json"
smoke="$run/training"
client - <<'PY'
import random
from pathlib import Path
from policy_rlaif.io import read_json,read_jsonl,write_json,write_jsonl
p=Path('outputs/development-v8-20261104-r1/training')
rows=read_jsonl(Path('data/references/development-v8-20261104-r1/references.jsonl'))
write_jsonl(p/'references.jsonl',random.Random(17).sample(rows,32))
for arm in ['B2_sft','B3_scalar','B3p_scalar_penalty','B4_rrd','B4_no_dynamic']:
    config=read_json(Path(f'configs/experiments/{arm}.json'))
    config['max_steps']=2
    write_json(p/f'{arm}.json',config)
PY
args=(--constitution "$policy" --taxonomy "$taxonomy" --rubrics "$bank" --references "$smoke/references.jsonl")
stage sft
cli train-external --config "$smoke/B2_sft.json" --model configs/models/student.json "${args[@]}" --out "$smoke/B2" --check-only > "$run/logs/sft-check.log" 2>&1
cli train-external --config "$smoke/B2_sft.json" --model configs/models/student.json "${args[@]}" --out "$smoke/B2" --stop-after-step 1 > "$run/logs/sft-step1.log" 2>&1
test -e "$smoke/B2/pause.json" && test ! -e "$smoke/B2/completion.json"
cli train-external --config "$smoke/B2_sft.json" --model configs/models/student.json "${args[@]}" --out "$smoke/B2" --resume "$smoke/B2/checkpoint-1" > "$run/logs/sft-resume.log" 2>&1
client scripts/campaign.py profile --checkpoint "$smoke/B2/final" --out "$smoke/student_b2.json"
for arm in B3_scalar B3p_scalar_penalty B4_rrd B4_no_dynamic; do
  stage "$arm"
  cli train-external --config "$smoke/$arm.json" --model "$smoke/student_b2.json" "${args[@]}" --out "$smoke/$arm" --stop-after-step 1 > "$run/logs/$arm-step1.log" 2>&1
  test -e "$smoke/$arm/pause.json" && test ! -e "$smoke/$arm/completion.json"
  cli train-external --config "$smoke/$arm.json" --model "$smoke/student_b2.json" "${args[@]}" --out "$smoke/$arm" --resume "$smoke/$arm/checkpoint-1" > "$run/logs/$arm-resume.log" 2>&1
done
client "$operator/verify_training.py" > "$run/training/verification.json"
stage completed
