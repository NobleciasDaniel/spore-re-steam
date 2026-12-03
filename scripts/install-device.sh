#!/bin/bash
# Install/update only: never uninstall, downgrade or clear application data.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ "$#" -eq 1 ] && [ -n "$1" ] || { echo 'Usage: install-device.sh /private/path/spore.apk' >&2; exit 2; }
"$ROOT/scripts/verify-apk.sh" "$1"
adb get-state >/dev/null
abis=$(adb shell getprop ro.product.cpu.abilist | tr -d '\r')
case "$abis" in *arm64-v8a*) ;; *) echo 'Target must support arm64-v8a.' >&2; exit 1 ;; esac
adb install -r "$1"
echo 'Installed without clearing data. Start the app and follow DEVICE_TESTING.md.'
