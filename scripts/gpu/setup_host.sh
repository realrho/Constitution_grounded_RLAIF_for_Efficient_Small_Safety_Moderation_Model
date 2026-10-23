#!/usr/bin/env bash
# One-time setup of a fresh Linux GPU host for the RRD pilot (see configs/gpu_runbook.md).
#
# Creates the training/client venv (.venv, Python 3.11, torch 2.9.1), a separate vLLM 0.18.1
# serving venv (torch 2.10.0), downloads the two pinned model snapshots into HF_HOME, records
# the host environment under outputs/host-setup-<UTC timestamp>/, and runs the offline test
# suite and validators.  It issues no model inference and changes no tracked file.
#
# Environment (all optional except HF_TOKEN when the models are gated):
#   PYTHON        interpreter used to create venvs          (default: python3.11)
#   VLLM_VENV     serving venv path                          (default: $HOME/vllm-0.18.1)
#   HF_HOME       Hugging Face cache root                    (default: $HOME/.cache/huggingface)
#   HF_TOKEN      read by huggingface_hub from the environment; never printed or stored
#   SKIP_DOWNLOAD=1  skip weight downloads (e.g. snapshots already present)
#   SKIP_TESTS=1     skip the unit-test suite
set -euo pipefail
set +x  # never trace: commands may run with secrets in the environment

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
PYTHON="${PYTHON:-python3.11}"
VLLM_VENV="${VLLM_VENV:-$HOME/vllm-0.18.1}"
export HF_HOME="${HF_HOME:-$HOME/.cache/huggingface}"

TEACHER_MODEL="Qwen/Qwen3.8-27B"
TEACHER_REVISION="1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0"
STUDENT_MODEL="Qwen/Qwen3.5-4B"
STUDENT_REVISION="851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"

log() { printf '[setup %s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }
die() { printf '[setup] ERROR: %s\n' "$*" >&2; exit 1; }

command -v "$PYTHON" >/dev/null || die "$PYTHON not found; install Python 3.11 or set PYTHON"
"$PYTHON" -c 'import sys; assert sys.version_info[:2] == (3, 11), sys.version' \
  || die "$PYTHON must be Python 3.11 (training pins were verified on 3.11)"
command -v nvidia-smi >/dev/null || die "nvidia-smi not found; this script targets an NVIDIA GPU host"

RECORD="outputs/host-setup-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$RECORD"
log "recording host facts in $RECORD"
nvidia-smi > "$RECORD/nvidia-smi.txt"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv > "$RECORD/gpu.csv"
git rev-parse HEAD > "$RECORD/source-commit.txt" 2>/dev/null || echo "not a git checkout" > "$RECORD/source-commit.txt"
git status --porcelain > "$RECORD/source-status.txt" 2>/dev/null || true
uname -a > "$RECORD/uname.txt"
df -h "$ROOT" "$HF_HOME" 2>/dev/null > "$RECORD/disk.txt" || df -h "$ROOT" > "$RECORD/disk.txt"

# 1. Training/client environment (also runs the policy-rlaif CLI against the servers).
if [[ ! -x .venv/bin/python ]]; then
  log "creating .venv"
  "$PYTHON" -m venv .venv
fi
log "installing policy-rlaif[train,search] into .venv"
.venv/bin/python -m pip install --upgrade pip >/dev/null
.venv/bin/python -m pip install -e '.[train,search]'
.venv/bin/python -m pip check
.venv/bin/python -m pip freeze > "$RECORD/packages-train.txt"
.venv/bin/python - <<'PY' | tee "$RECORD/torch.txt"
import torch
print("torch", torch.__version__, "cuda", torch.version.cuda)
assert torch.cuda.is_available(), "CUDA unavailable in .venv: install the CUDA wheel of torch 2.9.1"
print("device", torch.cuda.get_device_name(0), "bf16", torch.cuda.is_bf16_supported())
print("memory_GiB", round(torch.cuda.get_device_properties(0).total_memory / 2**30, 1))
PY

# 2. Separate serving environment (vLLM 0.18.1 pins torch 2.10.0; never mix with .venv).
if [[ ! -x "$VLLM_VENV/bin/vllm" ]]; then
  log "creating serving venv $VLLM_VENV"
  "$PYTHON" -m venv "$VLLM_VENV"
  "$VLLM_VENV/bin/python" -m pip install --upgrade pip >/dev/null
  "$VLLM_VENV/bin/python" -m pip install vllm==0.18.1
fi
"$VLLM_VENV/bin/python" -m pip check
"$VLLM_VENV/bin/python" -c 'import vllm; assert vllm.__version__ == "0.18.1", vllm.__version__; print("vllm", vllm.__version__)' \
  | tee "$RECORD/vllm.txt"
"$VLLM_VENV/bin/python" -m pip freeze > "$RECORD/packages-vllm.txt"

# 3. Pinned weights.  HF_TOKEN (if needed) is taken from the environment by huggingface_hub.
if [[ "${SKIP_DOWNLOAD:-0}" != "1" ]]; then
  log "downloading pinned snapshots into $HF_HOME (Teacher ~55 GB, Student ~10 GB)"
  .venv/bin/python - "$TEACHER_MODEL" "$TEACHER_REVISION" "$STUDENT_MODEL" "$STUDENT_REVISION" <<'PY'
import sys
from huggingface_hub import snapshot_download
pairs = list(zip(sys.argv[1::2], sys.argv[2::2]))
for repo, revision in pairs:
    path = snapshot_download(repo_id=repo, revision=revision)
    print(repo, revision, path)
PY
fi
for pair in "$TEACHER_MODEL:$TEACHER_REVISION" "$STUDENT_MODEL:$STUDENT_REVISION"; do
  model="${pair%%:*}"; revision="${pair##*:}"
  snapshot="$HF_HOME/hub/models--${model//\//--}/snapshots/$revision"
  [[ -f "$snapshot/config.json" ]] || die "missing pinned snapshot $snapshot (rerun without SKIP_DOWNLOAD, check HF_TOKEN/licence)"
  log "snapshot present: $snapshot"
  echo "$snapshot" >> "$RECORD/snapshots.txt"
done

# 4. Offline checks: no server, no inference.
if [[ "${SKIP_TESTS:-0}" != "1" ]]; then
  log "running unit tests and validators"
  HF_HUB_OFFLINE=1 .venv/bin/python -m unittest discover -s tests 2>&1 | tail -n 5 | tee "$RECORD/tests.txt"
fi
.venv/bin/python scripts/check_repository.py > "$RECORD/check_repository.json"
.venv/bin/python scripts/validate_policy_bundle.py --require-approved > "$RECORD/policy_bundle.json"
.venv/bin/python scripts/validate_query_corpus.py > "$RECORD/query_corpus.json"

log "host ready.  Next: export MODEL_API_KEY (any secret string) and run scripts/gpu/run_pilot.sh"
log "record: $RECORD"
