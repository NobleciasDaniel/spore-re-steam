#!/bin/bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PRIVATE=$(python3 "$ROOT/scripts/private-path.py" "${SPORE_PRIVATE_ROOT:-$HOME/Developer/spore-private}")
exec "$ROOT/android/build-deps.sh" arm64-v8a "$PRIVATE/build-inputs/deps-src" "$PRIVATE/build-inputs/deps/arm64-v8a"
