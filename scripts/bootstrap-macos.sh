#!/bin/bash
# Install host prerequisites without changing shell profiles or cleaning user caches.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ "$(uname -s)" = Darwin ] || { echo 'This bootstrap is for macOS; see BUILD_MACOS.md for Linux.' >&2; exit 2; }
command -v brew >/dev/null || { echo 'Install Homebrew first: https://brew.sh' >&2; exit 1; }
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1
missing=()
for formula in gh cmake ninja meson pkgconf glslang; do
    brew list --versions "$formula" >/dev/null 2>&1 || missing+=("$formula")
done
if [ "${#missing[@]}" -gt 0 ]; then brew install "${missing[@]}"; fi
[ -x "$ROOT/.venv/bin/python" ] || python3 -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/python" -m pip install -r "$ROOT/requirements-build.txt"
source "$ROOT/scripts/build-common.sh"
spore_java
NDK=$(spore_ndk)
spore_toolchain "$NDK"
echo 'Host tools ready. Game inputs and metadata still require independent validation.'
