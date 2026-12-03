#!/bin/bash
# Build only after the supplied executable/profile/metadata passes configuration checks.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/scripts/build-common.sh"
variant=arm64-v8a
arch=armv8.2-a+rcpc
case "${1:-}" in
    '') [ "$#" -eq 0 ] || exit 2 ;;
    --baseline) [ "$#" -eq 1 ] || exit 2; variant=arm64-v8a-v80; arch=armv8-a ;;
    *) echo 'Usage: build-native.sh [--baseline]' >&2; exit 2 ;;
esac
PRIVATE=$(python3 "$ROOT/scripts/private-path.py" "${SPORE_PRIVATE_ROOT:-$HOME/Developer/spore-private}")
OUT=$(python3 "$ROOT/scripts/private-path.py" "$PRIVATE/artifacts/android/$variant")
GEN=$(python3 "$ROOT/scripts/private-path.py" "${RECOMP_DIR:-$PRIVATE/build-inputs/recomp/all}")
PYTHON=${PYTHON:-$ROOT/.venv/bin/python}
[ -x "$PYTHON" ] || { echo 'Missing Python environment; run make bootstrap.' >&2; exit 1; }
"$PYTHON" -c 'import runpy,sys; runpy.run_path(sys.argv[1])' "$ROOT/tools/recomp/game.py"
"$PYTHON" "$ROOT/scripts/recompile-game.py" --output "$GEN" --check
python3 - "$GEN" "$ROOT" <<'PY'
from pathlib import Path
import sys
p, repo = [Path(v).expanduser().resolve() for v in sys.argv[1:]]
if p == repo or repo in p.parents:
    sys.exit('Generated game code must be outside the source repository.')
if not list(p.glob('*.c')):
    sys.exit('Missing generated C. Follow METADATA.md and BUILD_MACOS.md first.')
PY
NDK=$(spore_ndk)
export NDK
make -C "$ROOT/src/native" -j "$(spore_jobs)" PLATFORM=android ABI=arm64-v8a \
    RECOMP_DIR="$GEN" DEPS="${DEPS_ROOT:-$PRIVATE/build-inputs/deps}/arm64-v8a" \
    DXVK="${DXVK:-$PRIVATE/build-inputs/deps-src/dxvk}" OUT="$OUT" ARM_ARCH="$arch"
