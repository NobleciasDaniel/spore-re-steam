#!/bin/bash
# Capture only this running app. Never clear logcat or capture unrelated processes.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PRIVATE=${SPORE_PRIVATE_ROOT:-$HOME/Developer/spore-private}
adb get-state >/dev/null
pid=$(adb shell pidof com.sporere.game | tr -d '\r')
case "$pid" in ''|*[!0-9]*) echo 'Expected one running com.sporere.game process; launch the app first.' >&2; exit 1 ;; esac
OUT=$(python3 - "$ROOT" "$PRIVATE" <<'PY'
from pathlib import Path
import os, sys, tempfile
repo, root = [Path(p).expanduser().resolve() for p in sys.argv[1:]]
reports = (root / 'reports').resolve()
if any((p / '.git').exists() for p in (reports, *reports.parents)) or reports == repo or repo in reports.parents:
    sys.exit('Logs must remain outside source repositories.')
reports.mkdir(parents=True, exist_ok=True)
os.umask(0o077)
print(tempfile.mkdtemp(prefix='device-', dir=reports))
PY
)
adb logcat -d --pid="$pid" > "$OUT/app-logcat.txt"
{
    for key in ro.product.model ro.build.version.release ro.build.version.sdk ro.product.cpu.abilist; do
        printf '%s: ' "$key"; adb shell getprop "$key"
    done
    adb shell pm list features | sed -n '/vulkan/p'
    adb shell df -h /sdcard
} > "$OUT/device.txt"
printf 'Private diagnostics: %s\n' "$OUT"
