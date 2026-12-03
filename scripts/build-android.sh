#!/bin/bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
"$ROOT/scripts/build-native.sh"
"$ROOT/scripts/build-native.sh" --baseline
exec "$ROOT/scripts/package-apk.sh"
