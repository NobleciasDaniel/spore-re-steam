#!/bin/bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
python3 -m unittest discover -s tests -v
for script in scripts/*.sh android/*.sh; do bash -n "$script"; done
git diff --check
