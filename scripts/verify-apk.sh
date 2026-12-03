#!/bin/bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/scripts/build-common.sh"
[ "$#" -eq 1 ] && [ -f "$1" ] || { echo 'Usage: verify-apk.sh /private/path/spore.apk' >&2; exit 2; }
APK=$(spore_abspath "$1")
spore_java
SDK=$(spore_sdk)
BUILD_TOOLS=${BUILD_TOOLS:-$SDK/build-tools/36.0.0}
"$BUILD_TOOLS/apksigner" verify --verbose "$APK"
"$BUILD_TOOLS/zipalign" -c -P 16 4 "$APK"
"$BUILD_TOOLS/aapt2" dump badging "$APK" | python3 -c '
import sys
lines=sys.stdin.read().splitlines()
if not lines or not lines[0].startswith("package: name=" + chr(39) + "com.sporere.game" + chr(39)):
    sys.exit("Unexpected APK package; expected com.sporere.game")
'
python3 - "$APK" <<'PY'
import hashlib, pathlib, struct, sys, zipfile
apk = pathlib.Path(sys.argv[1])
with zipfile.ZipFile(apk) as archive:
    names = archive.namelist()
    required = ['classes.dex', 'AndroidManifest.xml'] + [
        'lib/arm64-v8a/' + lib for lib in ('libmain.so', 'libmain_v80.so', 'libSDL2.so', 'libdxvk_d3d9.so')]
    missing = [name for name in required if name not in names]
    if missing:
        sys.exit('Missing APK entries: ' + ', '.join(missing))
    if any(name.lower().endswith(('.exe', '.package', '.keystore', '.jks')) for name in names):
        sys.exit('Unexpected private game input or key bundled in APK')
    for name in required[2:]:
        with archive.open(name) as stream:
            header = stream.read(20)
        if len(header) < 20 or header[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<H', header, 18)[0] != 183:
            sys.exit('Not an ELF64 AArch64 library: ' + name)
digest = hashlib.sha256()
with apk.open('rb') as stream:
    for block in iter(lambda: stream.read(1024*1024), b''):
        digest.update(block)
print(digest.hexdigest() + '  ' + apk.name)
print('Structural and signing checks passed; gameplay remains unverified.')
PY
