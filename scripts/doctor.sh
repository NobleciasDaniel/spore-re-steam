#!/bin/bash
# Read-only diagnostics. Optional report redirection must remain private.
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/scripts/build-common.sh"
failures=0
printf 'Host: %s %s\n' "$(uname -s)" "$(uname -m)"
python3 - <<'PY'
import os, platform, shutil
print('Python:', platform.python_version())
print('Logical CPUs:', os.cpu_count())
print('Home free GiB:', round(shutil.disk_usage(os.path.expanduser('~')).free / 1024**3, 1))
PY
for tool in git cmake ninja meson pkg-config glslangValidator adb; do
    if command -v "$tool" >/dev/null; then printf 'OK tool: %s\n' "$tool";
    else printf 'MISSING tool: %s\n' "$tool"; failures=$((failures + 1)); fi
done
NDK=$(spore_ndk) && spore_toolchain "$NDK" || failures=$((failures + 1))
spore_java || failures=$((failures + 1))
SDK=$(spore_sdk)
for item in platforms/android-35/android.jar build-tools/36.0.0/aapt2 build-tools/36.0.0/apksigner; do
    [ -f "$SDK/$item" ] || { printf 'MISSING SDK component: %s\n' "$item"; failures=$((failures + 1)); }
done
PYTHON=${PYTHON:-$ROOT/.venv/bin/python}
if [ -x "$PYTHON" ]; then
    "$PYTHON" -c 'import capstone, pefile; print("Python recompiler dependencies available")' || failures=$((failures + 1))
else
    echo 'MISSING recompiler venv: run scripts/bootstrap-macos.sh'
    failures=$((failures + 1))
fi
if [ -n "${SPORERE_EXE:-}" ]; then
    "$PYTHON" -c 'import runpy,sys; runpy.run_path(sys.argv[1])' "$ROOT/tools/recomp/game.py" || failures=$((failures + 1))
else
    echo 'BLOCKED game build: set SPORERE_EXE and SPORERE_FUNCTIONS_CSV to verified private inputs'
    failures=$((failures + 1))
fi
echo 'Connected devices (authorization and gameplay must be checked separately):'
adb devices -l || failures=$((failures + 1))
printf 'Missing/blocked checks: %s\n' "$failures"
[ "$failures" -eq 0 ]
