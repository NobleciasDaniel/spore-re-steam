#!/bin/bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PRIVATE=$(python3 "$ROOT/scripts/private-path.py" "${SPORE_PRIVATE_ROOT:-$HOME/Developer/spore-private}")
export DEPS_ROOT=${DEPS_ROOT:-$PRIVATE/build-inputs/deps}
export SDL_SRC=${SDL_SRC:-$PRIVATE/build-inputs/deps-src/SDL2}
export ANDROID_BUILD=${ANDROID_BUILD:-$PRIVATE/artifacts/android}
APK_OUT=$(python3 "$ROOT/scripts/private-path.py" "${APK_OUT:-$PRIVATE/artifacts/apk}")
export APK_OUT
exec "$ROOT/android/build-apk.sh" arm64-v8a
