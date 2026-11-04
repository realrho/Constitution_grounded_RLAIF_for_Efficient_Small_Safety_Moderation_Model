#!/usr/bin/env bash
# Install only from the adjacent, verified transfer folder. Never installs a driver.
set -euo pipefail
bundle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
(cd -- "$bundle" && sha256sum -c SHA256SUMS)
if ! command -v python3.11 >/dev/null; then
  echo 'Python 3.11 is missing. Follow START_HERE.html: system prerequisites.' >&2
  exit 2
fi
exec python3.11 "$bundle/bootstrap.py" --bundle "$bundle" --work "${1:?Usage: bash setup.sh /absolute/new/work-directory}"
