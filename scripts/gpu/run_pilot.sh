#!/usr/bin/env bash
# Run the bounded RRD pilot on one local NVIDIA GPU (see configs/gpu_runbook.md).
#
# Sequence (one GPU, one server at a time; every artifact goes to new, Git-ignored paths):
#   inputs   build pilot inputs from drafts/rrd-candidate-v8 + runtime service copies
#   budget   tokenizer-only construction prompt-budget check (no server)
#   teacher  serve the fixed Teacher, record identity, preflight, rrd-prepare --stage teacher
#   gate     predeclared post-hoc diagnostics (scripts/diagnose_rrd_pilot.py); stop if blocked
#   student  serve the construction Student, rrd-prepare --stage student --resume
#   build    restart the Teacher, record a fresh identity, rrd-build
# It never runs reference generation for the 49,000-query split, training or final-test evaluation.
#
# Required environment:
#   RUN_ID                new identifier, e.g. rrd-pilot-20261101-v1 (history is never overwritten)
#   I_APPROVE_RRD_PILOT=1 operator confirmation that real model calls may run on this host; the inputs
#                         themselves need drafts/rrd-candidate-v8/approval.json (status approved_for_pilot),
#                         which build_rrd_pilot_inputs.py verifies before writing anything
# Optional environment:
#   MODE=build_pool|replacements  build_pool (138 rows, can reach rrd-build) or the 10 route-check rows
#                                 only (Teacher + gate, stops there)          default: build_pool
#   STOP_AFTER=inputs|budget|teacher|gate|student|build                       default: build
#   SAMPLES_PER_QUERY   Student responses per query (historical runs: 4)       default: 4
#   TEACHER_MAX_MODEL_LEN  served Teacher context; must equal teacher_service.json max_model_len
#   STUDENT_MAX_MODEL_LEN  served Student context                              default: 16384
#   TEACHER_PORT / STUDENT_PORT                                                default: 8000 / 18001
#   TEACHER_PARENT_ARCHIVE  exact approved failed B archive; imports Teacher records without calls
#   PREPARATION_PARENT_ARCHIVE  approved complete preparation; reuses Teacher + Student without calls
#   TEACHER_TIMEOUT / RRD_TIMEOUT  per-request seconds                          default: 600 / 1800
#   STUDENT_CONCURRENCY (1-4)                                                  default: 4
#   GPU_MEMORY_UTILIZATION                                                     default: 0.92
#   VLLM_VENV, HF_HOME   as in setup_host.sh
#   MODEL_API_KEY        bearer secret shared by client and servers; generated for this
#                        process if unset.  Never printed, logged or written to disk.
#   RESUME=1             continue an interrupted run with the same RUN_ID and settings: completed
#                        stages are skipped, cached calls are reused, a restarted Teacher gets a
#                        fresh identity record and the superseded record is kept beside it
# Exit codes: 0 success, 3 predeclared gate blocked, anything else = failure (see the run log).
set -euo pipefail
set +x  # never trace: the environment holds secrets

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
: "${RUN_ID:?set RUN_ID to a new run identifier, e.g. rrd-pilot-$(date -u +%Y%m%d)-v1}"
[[ "$RUN_ID" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "RUN_ID may only contain letters, digits, . _ -" >&2; exit 2; }
[[ "$RUN_ID" != . && "$RUN_ID" != .. ]] || { echo "RUN_ID must name a run directory" >&2; exit 2; }
if [[ "${I_APPROVE_RRD_PILOT:-}" != "1" ]]; then
  cat >&2 <<'MSG'
The pilot inputs come from drafts/rrd-candidate-v8 and need its approval record
(drafts/rrd-candidate-v8/approval.json, status approved_for_pilot; the v2 through v7 approvals
do not cover v8). This run issues real model calls on this host.
Read configs/gpu_runbook.md section 3, then confirm with I_APPROVE_RRD_PILOT=1.
MSG
  exit 2
fi

MODE="${MODE:-build_pool}"
STOP_AFTER="${STOP_AFTER:-build}"
SAMPLES_PER_QUERY="${SAMPLES_PER_QUERY:-4}"
TEACHER_PORT="${TEACHER_PORT:-8000}"
STUDENT_PORT="${STUDENT_PORT:-18001}"
TEACHER_TIMEOUT="${TEACHER_TIMEOUT:-600}"
RRD_TIMEOUT="${RRD_TIMEOUT:-1800}"
STUDENT_CONCURRENCY="${STUDENT_CONCURRENCY:-4}"
STUDENT_MAX_MODEL_LEN="${STUDENT_MAX_MODEL_LEN:-16384}"
GPU_MEMORY_UTILIZATION="${GPU_MEMORY_UTILIZATION:-0.92}"
VLLM_VENV="${VLLM_VENV:-$HOME/vllm-0.18.1}"
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"
PY="$ROOT/.venv/bin/python"
CLI="$ROOT/.venv/bin/policy-rlaif"
VLLM="$VLLM_VENV/bin/vllm"
STAGES=(inputs budget teacher gate student build)

for value in "$SAMPLES_PER_QUERY" "$TEACHER_PORT" "$STUDENT_PORT" "$STUDENT_CONCURRENCY" "$STUDENT_MAX_MODEL_LEN"; do
  [[ "$value" =~ ^[0-9]+$ ]] || { echo "numeric setting expected, got: $value" >&2; exit 2; }
done
(( SAMPLES_PER_QUERY >= 2 && SAMPLES_PER_QUERY <= 8 )) || { echo "SAMPLES_PER_QUERY must be 2..8" >&2; exit 2; }
case "$MODE" in build_pool|replacements) ;; *) echo "MODE must be build_pool or replacements" >&2; exit 2;; esac
[[ " ${STAGES[*]} " == *" $STOP_AFTER "* ]] || { echo "STOP_AFTER must be one of: ${STAGES[*]}" >&2; exit 2; }
[[ -x "$PY" && -x "$CLI" ]] || { echo "missing .venv; run scripts/gpu/setup_host.sh first" >&2; exit 2; }
command -v nvidia-smi >/dev/null || { echo "nvidia-smi not found; run on the NVIDIA GPU host" >&2; exit 2; }
[[ -x "$VLLM" ]] || { echo "missing $VLLM; run scripts/gpu/setup_host.sh or set VLLM_VENV" >&2; exit 2; }
# Reject an occupied Student port before an expensive Teacher preparation run.
"$PY" scripts/gpu/check_server_ports.py "$TEACHER_PORT" "$STUDENT_PORT"
if [[ -n "${TEACHER_PARENT_ARCHIVE:-}${PREPARATION_PARENT_ARCHIVE:-}" ]]; then
  [[ "$MODE" == build_pool && "${RESUME:-0}" != 1 ]] || {
    echo "approved Teacher import requires a fresh build_pool continuation" >&2; exit 2; }
fi
[[ -z "${TEACHER_PARENT_ARCHIVE:-}" || -z "${PREPARATION_PARENT_ARCHIVE:-}" ]] || {
  echo "choose exactly one parent archive mode" >&2; exit 2; }

TEACHER_MODEL=$("$PY" -c 'import json;print(json.load(open("configs/models/teacher_service.json"))["model"])')
TEACHER_REVISION=$("$PY" -c 'import json;print(json.load(open("configs/models/teacher_service.json"))["revision"])')
TRACKED_LEN=$("$PY" -c 'import json;print(json.load(open("configs/models/teacher_service.json"))["max_model_len"])')
TEACHER_MAX_MODEL_LEN="${TEACHER_MAX_MODEL_LEN:-$TRACKED_LEN}"
[[ "$TEACHER_MAX_MODEL_LEN" == "$TRACKED_LEN" ]] || {
  echo "TEACHER_MAX_MODEL_LEN=$TEACHER_MAX_MODEL_LEN differs from teacher_service.json max_model_len=$TRACKED_LEN;" \
       "a different served context needs a new recorded profile version" >&2; exit 2; }
STUDENT_MODEL=$("$PY" -c 'import json;print(json.load(open("configs/models/student_service.json"))["model"])')
STUDENT_REVISION=$("$PY" -c 'import json;print(json.load(open("configs/models/student_service.json"))["revision"])')
TEACHER_SNAPSHOT="$HF_HOME/hub/models--${TEACHER_MODEL//\//--}/snapshots/$TEACHER_REVISION"
[[ -f "$TEACHER_SNAPSHOT/config.json" ]] || { echo "missing Teacher snapshot $TEACHER_SNAPSHOT" >&2; exit 2; }
# Serve the canonical pinned snapshot so live argv and startup evidence bind the same files.
TEACHER_SNAPSHOT="$("$PY" -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$TEACHER_SNAPSHOT")"

RUN="$ROOT/outputs/$RUN_ID"
INPUTS="$RUN/inputs"
DATASET="$ROOT/data/construction/$RUN_ID/pilot.json"
BANK="$ROOT/artifacts/rrd/$RUN_ID"
POLICY=constitution/community_guidelines/policy.json
TAXONOMY=constitution/community_guidelines/taxonomy.json
if [[ -e "$RUN" && "${RESUME:-0}" != "1" ]]; then
  echo "$RUN exists; choose a new RUN_ID (or RESUME=1 to continue the same run)" >&2; exit 2
fi
mkdir -p "$RUN/logs"
exec > >(tee -a "$RUN/logs/run_pilot.log") 2>&1

if [[ -z "${MODEL_API_KEY:-}" ]]; then
  MODEL_API_KEY="$("$PY" -c 'import secrets;print(secrets.token_urlsafe(32))')"
fi
export MODEL_API_KEY
export VLLM_API_KEY="$MODEL_API_KEY"   # vLLM reads this; the value is never echoed

log() { printf '[pilot %s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }
done_stage() { [[ -f "$RUN/stage-$1.done" ]]; }
mark() { date -u +%Y-%m-%dT%H:%M:%SZ > "$RUN/stage-$1.done"; }
stop_here() {
  if [[ "$STOP_AFTER" == "$1" ]]; then log "STOP_AFTER=$1 reached; run artifacts in $RUN"; exit 0; fi
}

SERVER_PID=""
stop_server() {
  [[ -n "$SERVER_PID" ]] || return 0
  log "stopping server process group $SERVER_PID"
  kill -TERM -- "-$SERVER_PID" 2>/dev/null || true
  for _ in $(seq 1 90); do kill -0 -- "-$SERVER_PID" 2>/dev/null || break; sleep 2; done
  kill -KILL -- "-$SERVER_PID" 2>/dev/null || true
  SERVER_PID=""
  sleep 5  # let the driver release device memory before the next server starts
}
trap 'stop_server' EXIT
trap 'exit 130' INT TERM

SERVER_NAME=""
start_server() {  # name port model revision max_len api_model extra-args... (sets SERVER_PID, SERVER_NAME)
  local base=$1 name=$1 port=$2 model=$3 revision=$4 max_len=$5 api_model=$6; shift 6
  "$PY" scripts/gpu/check_server_ports.py "$port"
  local attempt=1
  # Server logs are write-once: a restart after RESUME=1 gets a new suffix, the old log is kept.
  while [[ -e "$RUN/logs/$name.log" ]]; do attempt=$((attempt + 1)); name="$base-a$attempt"; done
  SERVER_NAME=$name
  local logfile="$RUN/logs/$name.log"
  local cmd=("$VLLM" serve "$model" --revision "$revision" --tokenizer-revision "$revision"
             --dtype bfloat16 "$@" --max-model-len "$max_len"
             --gpu-memory-utilization "$GPU_MEMORY_UTILIZATION"
             --language-model-only --no-enable-prefix-caching --enforce-eager
             --host 127.0.0.1 --port "$port")
  printf '%q ' "${cmd[@]}" > "$RUN/logs/$name.command.txt"; echo >> "$RUN/logs/$name.command.txt"
  log "starting $name ($model@${revision:0:12}, max_model_len=$max_len, port $port)"
  # vLLM compilation helpers must come from its own environment, not the client venv.
  PATH="$VLLM_VENV/bin:$PATH" setsid nohup "${cmd[@]}" > "$logfile" 2>&1 < /dev/null &
  SERVER_PID=$!
  printf '{"pid": %d}\n' "$SERVER_PID" > "$RUN/logs/$name.process.json"
  # The API name can differ from the local model path used by the loader.
  "$PY" scripts/gpu/wait_for_server.py --base-url "http://127.0.0.1:$port/v1" --model "$api_model" \
    --pid "$SERVER_PID" --timeout 2400 || { tail -n 40 "$logfile"; exit 1; }
}

start_teacher() {  # name identity-out profile
  local name=$1 identity=$2 profile=$3
  start_server "$name" "$TEACHER_PORT" "$TEACHER_SNAPSHOT" "$TEACHER_REVISION" "$TEACHER_MAX_MODEL_LEN" "$TEACHER_MODEL" \
    --served-model-name "$TEACHER_MODEL" --tokenizer "$TEACHER_MODEL" \
    --quantization fp8 --kv-cache-dtype auto --max-num-seqs 4 --max-num-batched-tokens 8192 \
    --gdn-prefill-backend triton
  sleep 5  # the startup banner is flushed after /models first answers
  "$PY" scripts/record_teacher_server.py --profile "$profile" --process "$RUN/logs/$SERVER_NAME.process.json" \
    --log "$RUN/logs/$SERVER_NAME.log" --snapshot "$TEACHER_SNAPSHOT" --out "$identity"
}

supersede_identity() {  # identity path: after an interruption, keep old evidence and record anew
  local identity=$1 stamp
  [[ -e "$identity" ]] || return 0
  stamp=$(date -u +%Y%m%dT%H%M%SZ)
  log "preserving superseded identity evidence as ${identity%.json}.superseded-$stamp.*"
  mv "$identity" "${identity%.json}.superseded-$stamp.json"
  [[ -e "${identity%.json}.startup.log" ]] && mv "${identity%.json}.startup.log" "${identity%.json}.superseded-$stamp.startup.log"
  return 0
}

prepare() {  # stage [--resume]
  "$CLI" rrd-prepare --stage "$@" --queries "$INPUTS/$MODE.jsonl" --constitution "$POLICY" --taxonomy "$TAXONOMY" \
    --teacher "$RUN/teacher-service.json" --student "$RUN/student-service.json" \
    --samples-per-query "$SAMPLES_PER_QUERY" --out "$DATASET"
}

log "run $RUN_ID  mode=$MODE  stop_after=$STOP_AFTER  samples_per_query=$SAMPLES_PER_QUERY"
"$PY" - "$RUN/run_settings.json" <<PY
import json, subprocess, sys, datetime
settings = {"run_id": "$RUN_ID", "mode": "$MODE", "stop_after": "$STOP_AFTER",
            "teacher_port": $TEACHER_PORT, "student_port": $STUDENT_PORT,
            "samples_per_query": $SAMPLES_PER_QUERY, "teacher_max_model_len": $TEACHER_MAX_MODEL_LEN,
            "student_max_model_len": $STUDENT_MAX_MODEL_LEN, "teacher_timeout": $TEACHER_TIMEOUT,
            "rrd_timeout": $RRD_TIMEOUT, "student_concurrency": $STUDENT_CONCURRENCY,
            "gpu_memory_utilization": $GPU_MEMORY_UTILIZATION, "operator_approval": "I_APPROVE_RRD_PILOT=1",
            "source_commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or None,
            "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
path = sys.argv[1]
with open(path, "a", encoding="utf-8") as handle:
    handle.write(json.dumps(settings) + "\n")
PY
nvidia-smi > "$RUN/logs/nvidia-smi-start.txt"

# ---- inputs -------------------------------------------------------------------------------
if ! done_stage inputs; then
  "$PY" scripts/build_rrd_pilot_inputs.py --run-id "$RUN_ID" --out-root "$ROOT/outputs"
  "$PY" scripts/gpu/runtime_profiles.py --run-dir "$RUN" --teacher-port "$TEACHER_PORT" \
    --student-port "$STUDENT_PORT" --student-concurrency "$STUDENT_CONCURRENCY" \
    --teacher-timeout-seconds "$TEACHER_TIMEOUT" --rrd-timeout-seconds "$RRD_TIMEOUT" > "$RUN/runtime_profiles.json"
  "$PY" scripts/preflight.py --stage construction --require-ready \
    --teacher-service "$RUN/teacher-service.json" --student-service "$RUN/student-service.json" > "$RUN/preflight.json"
  mark inputs
fi
"$PY" - "$RUN" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, 'scripts/gpu')
from runtime_profiles import lock_pilot_run
run = Path(sys.argv[1])
settings = json.loads((run / 'run_settings.json').read_text(encoding='utf-8').splitlines()[-1])
lock_pilot_run(run, settings)
PY
stop_here inputs

# ---- budget (tokenizer only) ---------------------------------------------------------------
if ! done_stage budget; then
  HF_HUB_OFFLINE=1 "$PY" scripts/check_construction_prompt_budget.py --queries "$INPUTS/$MODE.jsonl" \
    --service "$RUN/rrd-service.json" --responses-per-example "$SAMPLES_PER_QUERY" \
    --out "$RUN/construction_prompt_budget.json" > "$RUN/logs/budget.txt"
  log "synthetic construction sizing scenarios fit; actual requests are checked before HTTP (report: $RUN/construction_prompt_budget.json)"
  mark budget
fi
stop_here budget

# ---- teacher -------------------------------------------------------------------------------
if ! done_stage teacher; then
  if [[ -n "${PREPARATION_PARENT_ARCHIVE:-}" ]]; then
    "$PY" scripts/gpu/import_pilot_preparation.py --archive "$PREPARATION_PARENT_ARCHIVE" --run-dir "$RUN" \
      > "$RUN/logs/preparation-import.log"
    log "reused 138 Teacher records and 548 Student responses; no preparation model calls"
  elif [[ -n "${TEACHER_PARENT_ARCHIVE:-}" ]]; then
    "$PY" scripts/gpu/import_pilot_teacher.py --archive "$TEACHER_PARENT_ARCHIVE" --run-dir "$RUN" \
      > "$RUN/logs/teacher-import.log"
    log "reused approved parent Teacher records; no Teacher reference calls"
  else
    supersede_identity "$RUN/teacher-prepare-identity.json"
    start_teacher teacher-prepare "$RUN/teacher-prepare-identity.json" "$RUN/teacher-service.json"
    log "Teacher preparation on $MODE"
    if [[ -f "${DATASET%.json}.prepare/progress.json" ]]; then prepare teacher --resume; else prepare teacher; fi
    nvidia-smi > "$RUN/logs/nvidia-smi-teacher.txt"
    stop_server
  fi
  mark teacher
fi
stop_here teacher

# ---- gate ----------------------------------------------------------------------------------
if ! done_stage gate; then
  coverage=()
  [[ "$MODE" == build_pool ]] && coverage=(--require-coverage)
  set +e
  "$PY" scripts/diagnose_rrd_pilot.py --queries "$INPUTS/$MODE.jsonl" --prepare-out "$DATASET" \
    --expected-routes "$INPUTS/expected_routes.jsonl" "${coverage[@]}" --out "$RUN/pilot_diagnostics.json"
  status=$?
  set -e
  if [[ $status -eq 3 ]]; then
    log "predeclared gate BLOCKED; preserved $RUN/pilot_diagnostics.json.  Do not resample; report the diagnosis."
    exit 3
  fi
  [[ $status -eq 0 ]] || exit "$status"
  mark gate
fi
stop_here gate
if [[ "$MODE" != build_pool ]]; then
  log "MODE=$MODE cannot reach the 14-category coverage guard; stopping after the gate"; exit 0
fi

# ---- student -------------------------------------------------------------------------------
if ! done_stage student; then
  if [[ -f "$RUN/preparation_import.json" ]]; then
    log "Student preparation already imported byte-for-byte; no Student server or sampling"
  else
    start_server student "$STUDENT_PORT" "$STUDENT_MODEL" "$STUDENT_REVISION" "$STUDENT_MAX_MODEL_LEN" "$STUDENT_MODEL" \
      --max-num-seqs "$STUDENT_CONCURRENCY"
    log "Student preparation ($SAMPLES_PER_QUERY responses per accepted reference)"
    prepare student --resume
    nvidia-smi > "$RUN/logs/nvidia-smi-student.txt"
    stop_server
  fi
  mark student
fi
stop_here student

# ---- build ---------------------------------------------------------------------------------
if ! done_stage build; then
  supersede_identity "$RUN/teacher-rrd-identity.json"
  start_teacher teacher-rrd "$RUN/teacher-rrd-identity.json" "$RUN/rrd-service.json"
  log "rrd-build (configs/rrd/default.json, max_weight unchanged)"
  build_resume=()
  [[ -f "$BANK/construction_lock.json" ]] && build_resume=(--resume)
  "$CLI" rrd-build "${build_resume[@]}" --dataset "$DATASET" --constitution "$POLICY" --taxonomy "$TAXONOMY" \
    --config configs/rrd/default.json --service "$RUN/rrd-service.json" --out "$BANK" \
    --exclude-queries data/queries/rl/queries.jsonl data/queries/validation/queries.jsonl data/queries/test/queries.jsonl
  nvidia-smi > "$RUN/logs/nvidia-smi-build.txt"
  stop_server
  mark build
fi
log "pilot complete.  Bank: $BANK  Diagnostics: $RUN/pilot_diagnostics.json"
log "Not run (separate approval): 49,000-query reference generation, training, final-test evaluation."
