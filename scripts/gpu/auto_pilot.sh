#!/usr/bin/env bash
# One-command RRD pilot on a fresh H100 host (see configs/gpu_runbook.md section 3a).
#
# Runs the recommended order and reports a single verdict:
#   0  host checks      nvidia-smi, GPU memory class, other GPU tenants, free disk
#   1  setup            scripts/gpu/setup_host.sh, only if .venv / serving venv / pinned snapshots are missing
#   2  check-only       build_rrd_pilot_inputs.py --check-only must report approved_for_pilot and 0 conflicts
#   3  budget           run_pilot.sh STOP_AFTER=budget (tokenizer only, no model inference)
#   4  full pilot       run_pilot.sh RESUME=1 on the same RUN_ID (teacher -> gate -> student -> build)
#                       with a continuous nvidia-smi sampler for peak-memory evidence
#   5  verdict          scripts/gpu/summarize_pilot.py writes PILOT_RESULT.json / PILOT_RESULT.md,
#                       prints SUCCEEDED / BLOCKED / FAILED and sends an optional notification
#
# It stops after the pilot.  It never runs the 49,000-query reference generation, training,
# validation sweeps or final-test evaluation; those need separate human approval.
#
# Required environment:
#   I_APPROVE_RRD_PILOT=1  operator confirmation that real model calls may run on this host
# Optional environment:
#   RUN_ID               new run identifier                    default: rrd-pilot-<UTC timestamp>
#   RESUME=1             continue an interrupted autopilot run with the same RUN_ID
#   PREFLIGHT_ONLY=1     stop after step 3 (no model inference); resume later with RESUME=1
#   GPU_SAMPLE_SECONDS   sampler interval                      default: 5
#   ALLOW_SMALL_GPU=1    do not refuse a GPU under 80,000 MiB (the Teacher at 131,072 tokens will likely fail)
#   ALLOW_BUSY_GPU=1     do not refuse a GPU that already has more than 2 GiB in use
#   NOTIFY_WEBHOOK_URL   POST the verdict (URL is never printed or put on a command line)
#   NOTIFY_FORMAT        slack | feishu | raw                  default: slack
#   NOTIFY_CMD           shell command run after the verdict with PILOT_STATUS and PILOT_RESULT_JSON set
#   plus every setup_host.sh / run_pilot.sh setting (HF_HOME, HF_TOKEN, VLLM_VENV, MODE,
#   SAMPLES_PER_QUERY, ports, timeouts, GPU_MEMORY_UTILIZATION, MODEL_API_KEY).  STOP_AFTER is ignored.
# Exit codes: 0 pilot succeeded, 3 predeclared gate blocked, 2 refused before running, 1 failed.
set -euo pipefail
set +x  # never trace: the environment may hold HF_TOKEN, MODEL_API_KEY or a webhook URL

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

if [[ "${I_APPROVE_RRD_PILOT:-}" != "1" ]]; then
  cat >&2 <<'MSG'
auto_pilot.sh runs real Teacher/Student model calls on this host (the RRD pilot only).
The pilot inputs require drafts/rrd-candidate-v7/approval.json (approved_for_pilot).
Read configs/gpu_runbook.md section 3a, then confirm with I_APPROVE_RRD_PILOT=1.
MSG
  exit 2
fi

RUN_ID="${RUN_ID:-rrd-pilot-$(date -u +%Y%m%dT%H%M%SZ)}"
[[ "$RUN_ID" =~ ^[A-Za-z0-9._-]+$ && "$RUN_ID" != . && "$RUN_ID" != .. && "$RUN_ID" != autopilot ]] \
  || { echo "RUN_ID may only contain letters, digits, . _ - (and must not be 'autopilot')" >&2; exit 2; }
MODE="${MODE:-build_pool}"
GPU_SAMPLE_SECONDS="${GPU_SAMPLE_SECONDS:-5}"
[[ "$GPU_SAMPLE_SECONDS" =~ ^[0-9]+$ && "$GPU_SAMPLE_SECONDS" -ge 1 ]] || { echo "GPU_SAMPLE_SECONDS must be a positive integer" >&2; exit 2; }
export MODE I_APPROVE_RRD_PILOT
unset STOP_AFTER
export VLLM_VENV="${VLLM_VENV:-$HOME/vllm-0.18.1}"
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"

RUN="$ROOT/outputs/$RUN_ID"
AUTO_ROOT="$ROOT/outputs/autopilot/$RUN_ID"
if [[ "${RESUME:-0}" != "1" ]] && [[ -e "$RUN" || -e "$AUTO_ROOT" ]]; then
  echo "outputs for $RUN_ID exist; choose a new RUN_ID or set RESUME=1 to continue that run" >&2; exit 2
fi
attempt=1
while [[ -e "$AUTO_ROOT/attempt-$attempt" ]]; do attempt=$((attempt + 1)); done
AUTO="$AUTO_ROOT/attempt-$attempt"
mkdir -p "$AUTO"
exec > >(tee -a "$AUTO/autopilot.log") 2>&1

log() { printf '[autopilot %s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }
SAMPLER_PID=""
stop_sampler() {
  [[ -n "$SAMPLER_PID" ]] || return 0
  kill "$SAMPLER_PID" 2>/dev/null || true
  wait "$SAMPLER_PID" 2>/dev/null || true
  SAMPLER_PID=""
}
trap 'stop_sampler' EXIT

verdict() {  # exit-code phase reason
  local code=$1 phase=$2 reason=${3:-}
  stop_sampler
  local py="$ROOT/.venv/bin/python"
  [[ -x "$py" ]] || py="$(command -v python3.11 || command -v python3)"
  set +e
  PYTHONPATH="$ROOT/src" "$py" scripts/gpu/summarize_pilot.py --root "$ROOT" --run-id "$RUN_ID" --mode "$MODE" \
    --exit-code "$code" --phase "$phase" --reason "$reason" --gpu-samples "$AUTO/gpu_memory_samples.csv" --out-dir "$AUTO"
  local status=$?
  set -e
  notify
  exit "$status"
}

notify() {
  local result="$AUTO/PILOT_RESULT.json" pilot_status="unknown"
  [[ -f "$result" ]] && pilot_status=$(sed -n 's/^  "status": "\([a-z_]*\)".*/\1/p' "$result" | head -n 1)
  if [[ -n "${NOTIFY_WEBHOOK_URL:-}" && -f "$AUTO/notification.txt" ]]; then
    local payload="$AUTO/notification-payload.json" py="$ROOT/.venv/bin/python"
    [[ -x "$py" ]] || py="$(command -v python3)"
    "$py" - "$AUTO/notification.txt" "${NOTIFY_FORMAT:-slack}" > "$payload" <<'PY'
import json, sys
text = open(sys.argv[1], encoding="utf-8").read()
fmt = sys.argv[2]
if fmt == "feishu":
    body = {"msg_type": "text", "content": {"text": text}}
elif fmt == "raw":
    body = {"text": text}
else:
    body = {"text": text}
print(json.dumps(body, ensure_ascii=False))
PY
    # The URL is passed through a curl config on a pipe so it never appears in ps output or logs.
    local http
    http=$(printf 'url = "%s"\n' "$NOTIFY_WEBHOOK_URL" | curl -sS -m 20 -o /dev/null -w '%{http_code}' \
             -H 'Content-Type: application/json' --data-binary "@$payload" -K - 2>/dev/null) || http="error"
    log "webhook notification sent (HTTP $http)"
  fi
  if [[ -n "${NOTIFY_CMD:-}" ]]; then
    PILOT_STATUS="$pilot_status" PILOT_RESULT_JSON="$result" bash -c "$NOTIFY_CMD" || log "NOTIFY_CMD returned nonzero"
  fi
  printf '\a'
}

trap 'trap - INT TERM; verdict 130 interrupted "interrupted by a signal; rerun with the same RUN_ID and RESUME=1"' INT TERM
log "autopilot $RUN_ID (attempt $attempt)  mode=$MODE  record: $AUTO"

# ---- 0. host checks ----------------------------------------------------------------------------
command -v nvidia-smi >/dev/null || { log "nvidia-smi not found"; verdict 2 host "nvidia-smi not found; run on the NVIDIA GPU host"; }
nvidia-smi > "$AUTO/nvidia-smi-host.txt" || verdict 2 host "nvidia-smi failed; check the driver"
nvidia-smi --query-gpu=index,name,memory.total,memory.used,driver_version --format=csv,noheader,nounits > "$AUTO/gpu.csv"
gpu_total=$(head -n 1 "$AUTO/gpu.csv" | awk -F', ' '{print $3}')
gpu_used=$(head -n 1 "$AUTO/gpu.csv" | awk -F', ' '{print $4}')
log "GPU 0: $(head -n 1 "$AUTO/gpu.csv" | awk -F', ' '{print $2}')  total ${gpu_total} MiB  in use ${gpu_used} MiB"
if (( gpu_total < 80000 )) && [[ "${ALLOW_SMALL_GPU:-0}" != "1" ]]; then
  verdict 2 host "GPU 0 has ${gpu_total} MiB; the pilot needs an 80 GB-class GPU (set ALLOW_SMALL_GPU=1 to try anyway)"
fi
if (( gpu_used > 2048 )) && [[ "${ALLOW_BUSY_GPU:-0}" != "1" ]]; then
  verdict 2 host "GPU 0 already has ${gpu_used} MiB in use; stop other processes (or set ALLOW_BUSY_GPU=1)"
fi
mkdir -p "$HF_HOME"
df -h "$ROOT" "$HF_HOME" > "$AUTO/disk.txt" 2>/dev/null || true
free_gb=$(df -Pk "$HF_HOME" | awk 'NR==2 {print int($4/1048576)}')
log "free disk at HF_HOME: ${free_gb} GiB"

# The repository validators enumerate files with git; a plain unzip has no .git directory.
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  command -v git >/dev/null || verdict 2 host "not a git checkout and git is not installed; install git or use git clone"
  log "no .git found (plain download); creating a local snapshot repository for the validators (never pushed)"
  git init -q && git add -A && git -c user.name=autopilot -c user.email=autopilot@localhost commit -qm "Local snapshot for auto_pilot.sh" \
    || verdict 2 host "could not create the local snapshot repository"
fi
git rev-parse HEAD > "$AUTO/source-commit.txt"
git status --porcelain > "$AUTO/source-status.txt"

# ---- 1. setup (only what is missing) ----------------------------------------------------------
snapshot_ok() {  # profile
  local py="$ROOT/.venv/bin/python"
  [[ -x "$py" ]] || return 1
  local path
  path=$("$py" -c 'import json,os,sys;p=json.load(open(sys.argv[1]));print(os.path.join(os.environ["HF_HOME"],"hub","models--"+p["model"].replace("/","--"),"snapshots",p["revision"],"config.json"))' "$1")
  [[ -f "$path" ]]
}
if [[ -x .venv/bin/policy-rlaif && -x "$VLLM_VENV/bin/vllm" ]] && snapshot_ok configs/models/teacher_service.json \
   && snapshot_ok configs/models/student_service.json; then
  log "step 1: environment and pinned snapshots present; setup skipped"
else
  if (( free_gb < 120 )); then log "WARNING: under 120 GiB free at HF_HOME; downloads (~65 GB) and venvs may not fit"; fi
  log "step 1: running scripts/gpu/setup_host.sh (venvs, ~65 GB of pinned weights, offline tests)"
  bash scripts/gpu/setup_host.sh || verdict 1 setup "setup_host.sh failed; see $AUTO/autopilot.log"
fi

# ---- 2. identifier-only isolation checks (no GPU) ---------------------------------------------
log "step 2: build_rrd_pilot_inputs.py --check-only"
set +e
.venv/bin/python scripts/build_rrd_pilot_inputs.py --candidate-dir drafts/rrd-candidate-v7 --check-only > "$AUTO/check_only.json"
status=$?
set -e
check=$(.venv/bin/python -c 'import json,sys
try:
    r=json.load(open(sys.argv[1]))
except Exception as e:
    print("unreadable report"); raise SystemExit
bad=[]
if r.get("approval")!="approved_for_pilot": bad.append("approval="+str(r.get("approval")))
if r.get("conflicts")!=0: bad.append("conflicts="+str(r.get("conflicts")))
c=r.get("counts",{})
if c!={"replacements":8,"build_pool":136}: bad.append("counts="+json.dumps(c))
print("; ".join(bad) or "ok")' "$AUTO/check_only.json")
if [[ $status -ne 0 || "$check" != ok ]]; then
  verdict 2 check-only "check-only refused (exit $status): $check"
fi
log "check-only: approved_for_pilot, 0 conflicts, 8 replacements / 136 build-pool rows"

# ---- 3. budget stage (tokenizer only) ---------------------------------------------------------
if [[ -f "$RUN/stage-budget.done" ]]; then
  log "step 3: budget stage already complete for $RUN_ID"
else
  log "step 3: run_pilot.sh STOP_AFTER=budget (no model inference)"
  run_resume=0
  [[ -e "$RUN" ]] && run_resume=1
  set +e
  RUN_ID="$RUN_ID" RESUME="$run_resume" STOP_AFTER=budget bash scripts/gpu/run_pilot.sh
  status=$?
  set -e
  [[ $status -eq 0 ]] || verdict "$status" budget "run_pilot.sh stopped in inputs/budget (exit $status)"
fi
if [[ "${PREFLIGHT_ONLY:-0}" == "1" ]]; then
  verdict 0 preflight "PREFLIGHT_ONLY=1: setup, isolation checks and prompt budget passed; no model was called"
fi

# ---- 4. full pilot with a continuous memory sampler ------------------------------------------
log "step 4: full pilot (teacher -> gate -> student -> build), sampling GPU memory every ${GPU_SAMPLE_SECONDS}s"
TZ=UTC nvidia-smi --query-gpu=timestamp,index,name,memory.used,memory.total,utilization.gpu \
  --format=csv,nounits -l "$GPU_SAMPLE_SECONDS" > "$AUTO/gpu_memory_samples.csv" 2>/dev/null &
SAMPLER_PID=$!
set +e
RUN_ID="$RUN_ID" RESUME=1 STOP_AFTER=build bash scripts/gpu/run_pilot.sh
status=$?
set -e
verdict "$status" full ""
