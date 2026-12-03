#!/bin/bash
# Compile synthetic inputs only. This does not build or run Spore.
set -euo pipefail
umask 077
ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/scripts/build-common.sh"
if [ "${1:-}" = --help ]; then
    echo 'Usage: scripts/toolchain-smoke.sh'
    echo 'Checks Android ARM64 C compilation, Java/DEX, resources, alignment and signing.'
    echo 'Writes synthetic artifacts under SPORE_PRIVATE_ROOT/artifacts (outside Git).'
    echo 'No game content, account, device, or functional game APK is involved.'
    exit 0
fi
[ $# -eq 0 ] || { echo "Unknown argument; use --help" >&2; exit 2; }
NDK=$(spore_ndk)
TC=$(spore_toolchain "$NDK")
SDK=$(spore_sdk)
spore_java
BUILD_TOOLS=${BUILD_TOOLS:-$SDK/build-tools/36.0.0}
PLATFORM_JAR=${PLATFORM_JAR:-$SDK/platforms/android-35/android.jar}
PRIVATE=${SPORE_PRIVATE_ROOT:-$HOME/Developer/spore-private}
ARTIFACTS=$(python3 - "$PRIVATE/artifacts" "$ROOT" <<'PY'
from pathlib import Path
import sys
output, repo = (Path(value).expanduser().resolve() for value in sys.argv[1:])
if output == repo or repo in output.parents:
    sys.exit('Synthetic artifacts and debug keys must be outside the source repository.')
output.mkdir(parents=True, exist_ok=True, mode=0o700)
print(output)
PY
)
OUT=$(mktemp -d "$ARTIFACTS/toolchain-smoke.XXXXXX")
# The temporary debug key never leaves this private directory and is removed on exit.
trap 'rm -f "$OUT/debug.keystore"' EXIT
printf 'int spore_toolchain_smoke(void) { return 26; }\n' > "$OUT/smoke.c"
"$TC/aarch64-linux-android26-clang" -shared -fPIC -Wl,--no-undefined \
    "$OUT/smoke.c" -o "$OUT/libsmoke.so"
"$TC/llvm-readelf" -h "$OUT/libsmoke.so" > "$OUT/elf-header.txt"
"$TC/llvm-strip" --strip-unneeded "$OUT/libsmoke.so"
printf 'public class Smoke { public static int api() { return 26; } }\n' > "$OUT/Smoke.java"
javac --release 11 -d "$OUT" "$OUT/Smoke.java"
mkdir "$OUT/dex"
"$BUILD_TOOLS/d8" --release --min-api 26 --lib "$PLATFORM_JAR" \
    --output "$OUT/dex" "$OUT/Smoke.class"
"$BUILD_TOOLS/aapt2" compile --dir "$ROOT/android/res" -o "$OUT/res.zip"
"$BUILD_TOOLS/aapt2" link -o "$OUT/base.apk" -I "$PLATFORM_JAR" \
    --manifest "$ROOT/android/AndroidManifest.xml" -R "$OUT/res.zip" \
    --auto-add-overlay --min-sdk-version 26 --target-sdk-version 35
keytool -genkeypair -keystore "$OUT/debug.keystore" -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 1 \
    -dname 'CN=Android Debug,O=Android,C=US' > "$OUT/keytool.txt" 2>&1
"$BUILD_TOOLS/zipalign" -P 16 -f 4 "$OUT/base.apk" "$OUT/aligned.apk"
"$BUILD_TOOLS/apksigner" sign --ks "$OUT/debug.keystore" \
    --ks-pass pass:android --key-pass pass:android \
    --out "$OUT/toolchain-resource-smoke.apk" "$OUT/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose "$OUT/toolchain-resource-smoke.apk" > "$OUT/signature.txt"
"$BUILD_TOOLS/zipalign" -c -P 16 4 "$OUT/toolchain-resource-smoke.apk"
python3 - "$OUT" "$NDK" <<'PY'
import hashlib
import json
from pathlib import Path
import sys
output = Path(sys.argv[1])
header = (output / 'elf-header.txt').read_text()
if 'AArch64' not in header or 'ELF64' not in header:
    sys.exit('Unexpected compiler output: expected ELF64 AArch64')
apk = output / 'toolchain-resource-smoke.apk'
digest = hashlib.sha256(apk.read_bytes()).hexdigest()
(output / 'toolchain-resource-smoke.apk.sha256').write_text(f'{digest}  {apk.name}\n')
report = {'synthetic_only': True, 'game_build': False, 'runtime_verified': False,
          'ndk_revision': (Path(sys.argv[2]) / 'source.properties').read_text(),
          'checks': ['aarch64_compile_link_strip', 'java11_to_dex', 'android_resources',
                     'apk_sign_verify', 'zip_alignment'], 'apk_sha256': digest}
(output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
(output / 'README.txt').write_text(
    'SYNTHETIC TOOLCHAIN TEST ONLY. Do not install or distribute this APK.\n'
    'It contains resources and a manifest, no game, no activity implementation,\n'
    'and no native runtime. Java and native outputs were tested separately.\n')
PY
echo "Synthetic toolchain checks passed. Private evidence: $OUT"
echo 'This is not a Spore APK and does not establish gameplay or runtime compatibility.'
