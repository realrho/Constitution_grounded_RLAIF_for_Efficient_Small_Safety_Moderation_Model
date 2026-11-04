#!/usr/bin/env bash
# Set up a connected, independent H100 host. No inference or training runs here.
set -euo pipefail
set +x
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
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
