#!/bin/bash
# Shared host discovery; compatible with macOS /bin/bash 3.2 and Linux Bash.
# Source this file, or run it with sdk, ndk, toolchain, or jobs.
spore_sdk() {
    if [ -n "${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}" ]; then
        printf '%s\n' "${ANDROID_HOME:-$ANDROID_SDK_ROOT}"
    elif [ "$(uname -s)" = Darwin ]; then
        printf '%s\n' "$HOME/Library/Android/sdk"
    else
        printf '%s\n' "$HOME/Android/Sdk"
    fi
}

spore_ndk() {
    local ndk="${NDK:-${ANDROID_NDK_HOME:-${ANDROID_NDK_LATEST_HOME:-}}}"
    [ -n "$ndk" ] || ndk="$(spore_sdk)/ndk/28.2.13676358"
    if [ ! -f "$ndk/source.properties" ]; then
        echo "Android NDK missing: $ndk. Install 28.2.13676358 or set ANDROID_NDK_HOME." >&2
        return 1
    fi
    printf '%s\n' "$ndk"
}

spore_toolchain() {
    local ndk="$1" os="${2:-$(uname -s)}" arch="${3:-$(uname -m)}" tag
    case "$os:$arch" in
        Darwin:arm64)
            # Google's darwin-x86_64 directory can contain universal Apple Silicon tools.
            if [ -d "$ndk/toolchains/llvm/prebuilt/darwin-arm64" ]; then
                tag=darwin-arm64
            else
                tag=darwin-x86_64
            fi ;;
        Darwin:x86_64) tag=darwin-x86_64 ;;
        Linux:x86_64) tag=linux-x86_64 ;;
        *) echo "Unsupported NDK host: $os/$arch. Use an NDK-supported host." >&2; return 1 ;;
    esac
    local bin="$ndk/toolchains/llvm/prebuilt/$tag/bin"
    if [ ! -x "$bin/clang" ]; then
        echo "Missing NDK compiler: $bin/clang" >&2
        return 1
    fi
    printf '%s\n' "$bin"
}

spore_abspath() {
    python3 -c 'import os, sys; print(os.path.abspath(os.path.expanduser(sys.argv[1])))' "$1"
}

spore_apk_output() {
    python3 - "$1" "$2" <<'PY'
from pathlib import Path
import sys
output, repo = (Path(value).expanduser().resolve() for value in sys.argv[1:])
home = Path.home().resolve()
if output == home or output in home.parents or output == repo or output in repo.parents:
    sys.exit('Unsafe APK_OUT: choose a dedicated build output directory, not a root or home directory.')
if repo in output.parents and repo / 'build' not in output.parents:
    sys.exit('APK_OUT inside the repository must be a subdirectory of build/.')
print(output)
PY
}

spore_jobs() {
    if [ -n "${JOBS:-}" ]; then
        case "$JOBS" in *[!0-9]*|0) echo 'JOBS must be a positive integer' >&2; return 1 ;; esac
        [ "$JOBS" -gt 0 ] || { echo 'JOBS must be a positive integer' >&2; return 1; }
        printf '%s\n' "$JOBS"
    else
        # Generated game translation units consume substantial memory. Start conservatively.
        python3 -c 'import os; print(min(os.cpu_count() or 1, 8))'
    fi
}

spore_java() {
    if [ -z "${JAVA_HOME:-}" ] && [ "$(uname -s)" = Darwin ]; then
        JAVA_HOME=$(/usr/libexec/java_home 2>/dev/null) || JAVA_HOME=
        if [ -z "$JAVA_HOME" ] && [ -x '/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin/javac' ]; then
            JAVA_HOME='/Applications/Android Studio.app/Contents/jbr/Contents/Home'
        fi
    fi
    if [ -n "${JAVA_HOME:-}" ]; then
        export JAVA_HOME
        export PATH="$JAVA_HOME/bin:$PATH"
    fi
    javac -version >/dev/null 2>&1 || { echo 'A JDK 11 or newer is required; set JAVA_HOME.' >&2; return 1; }
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then
    case "${1:-}" in
        sdk) spore_sdk ;;
        ndk) spore_ndk ;;
        toolchain) ndk=$(spore_ndk) && spore_toolchain "$ndk" ;;
        jobs) spore_jobs ;;
        *) echo "Usage: $0 {sdk|ndk|toolchain|jobs}" >&2; exit 2 ;;
    esac
fi
