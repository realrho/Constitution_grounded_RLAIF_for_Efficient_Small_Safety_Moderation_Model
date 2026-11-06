#!/usr/bin/env bash
# Set up a connected, independent H100 host. No inference or training runs here.
set -euo pipefail
set +x
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
# Catch unpacked ZIPs before uv can download a Python interpreter.
if [[ ! -e .git ]]; then
  echo 'Git history is required. Clone main from GitHub into a new directory (no ZIP or --depth); see docs/h100_experiment_guide_ko.html#transfer.' >&2
  exit 2
fi
PYTHON="${PYTHON:-python3.11}"
if ! command -v "$PYTHON" >/dev/null; then
  if command -v uv >/dev/null; then
    uv python install 3.11
    PYTHON="$(uv python find 3.11)"
  else
    echo 'Install Python 3.11 or uv first; see docs/h100_experiment_guide_ko.html#transfer.' >&2
    exit 2
  fi
fi
exec "$PYTHON" scripts/gpu/setup_experiment.py "$@"
