#!/bin/bash
# Packages the APK without Gradle: SDL's Java activity + ours -> classes.dex, the manifest -> aapt2, native
# libraries for the requested ABIs, then zipalign and apksigner (debug key).
#
# Usage: android/build-apk.sh [abi ...]          (default: arm64-v8a)
# Needs: build/android/<abi>/libmain.so (make -C src/native PLATFORM=android ABI=<abi>) and the libraries from
# android/build-deps.sh in $DEPS_ROOT/<abi>/lib. Output: build/apk/spore.apk
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/scripts/build-common.sh"
NDK=$(spore_ndk)
TC=$(spore_toolchain "$NDK")
export NDK

SDK=$(spore_sdk)
spore_java
BUILD_TOOLS=${BUILD_TOOLS:-$SDK/build-tools/36.0.0}
PLATFORM_JAR=${PLATFORM_JAR:-$SDK/platforms/android-35/android.jar}
DEPS_ROOT=${DEPS_ROOT:-$HOME/spore-re-data/android-deps}
ANDROID_BUILD=${ANDROID_BUILD:-$ROOT/build/android}  # where libmain.so is (another folder for the PGO builds)
APK_NAME=${APK_NAME:-spore.apk}
TURNIP_ROOT=${TURNIP_ROOT:-$HOME/spore-re-data/android-turnip}
SDL_SRC=${SDL_SRC:-$HOME/spore-re-data/android-deps-src/SDL2}
KEYSTORE=${KEYSTORE:-$HOME/.android/debug.keystore}
ABIS=("${@:-arm64-v8a}")

# Fail before touching intermediate output when required inputs are unavailable.
for tool in aapt2 d8 zipalign apksigner; do
    [ -x "$BUILD_TOOLS/$tool" ] || { echo "Missing SDK tool: $BUILD_TOOLS/$tool" >&2; exit 1; }
done
[ -f "$PLATFORM_JAR" ] || { echo "Missing Android platform jar: $PLATFORM_JAR" >&2; exit 1; }
[ -f "$KEYSTORE" ] || {
    echo "Missing debug keystore: $KEYSTORE. Create a local debug key; never commit it." >&2
    exit 1
}

OUT=$(spore_apk_output "${APK_OUT:-$ROOT/build/apk}" "$ROOT")
case "$APK_NAME" in
    ''|*/*|*\\*|.|..) echo 'APK_NAME must be a file name, not a path.' >&2; exit 2 ;;
esac
# intermediates only: the APKs of the other variants (spore.apk, spore-vk11.apk) stay
rm -rf "$OUT/classes" "$OUT/dex" "$OUT/pkg" "$OUT/base.apk" "$OUT/aligned.apk" "$OUT/res.zip"
mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/pkg"

# Java: SDL's activity classes plus ours.
javac --release 11 -nowarn -cp "$PLATFORM_JAR" -d "$OUT/classes" \
    "$SDL_SRC"/android-project/app/src/main/java/org/libsdl/app/*.java "$ROOT"/android/java/com/sporere/game/*.java "$ROOT"/android/java/org/libsdl/app/*.java
CLASS_FILES=()
while IFS= read -r -d '' class_file; do CLASS_FILES+=("$class_file"); done < <(find "$OUT/classes" -name '*.class' -print0)
"$BUILD_TOOLS/d8" --release --min-api 26 --lib "$PLATFORM_JAR" --output "$OUT/dex" "${CLASS_FILES[@]}"

# Resources (launcher icon; tools/make_icon.py draws it).
"$BUILD_TOOLS/aapt2" compile --dir "$ROOT/android/res" -o "$OUT/res.zip"
"$BUILD_TOOLS/aapt2" link -o "$OUT/base.apk" -I "$PLATFORM_JAR" --manifest "$ROOT/android/AndroidManifest.xml" \
    -R "$OUT/res.zip" --auto-add-overlay --min-sdk-version 26 --target-sdk-version 35

cp "$OUT/dex/classes.dex" "$OUT/pkg/"
for abi in "${ABIS[@]}"; do
    mkdir -p "$OUT/pkg/lib/$abi"
    cp "$ANDROID_BUILD/$abi/libmain.so" "$DEPS_ROOT/$abi"/lib/lib{SDL2,dxvk_d3d9}.so "$OUT/pkg/lib/$abi/"
    # DXVK 1.9.2 from build-vk11.sh for Adreno 8xx (SporeActivity.adreno8xx); DXVK19= leaves it out
    DXVK19=${DXVK19-$HOME/spore-re-data/android-deps-vk11}
    if [ -n "$DXVK19" ] && [ -e "$DXVK19/$abi/lib/libdxvk_d3d9.so" ]; then
        cp "$DXVK19/$abi/lib/libdxvk_d3d9.so" "$OUT/pkg/lib/$abi/libdxvk_d3d9_19.so"
    fi
    # arm64: libmain.so targets ARMv8.2 + RCpc; the ARMv8.0 build for older cores (make ... ARM_ARCH=armv8-a
    # OUT=../../build/android/arm64-v8a-v80) ships next to it, SporeActivity picks one at run time.
    # The Turnip probe program (an executable, named like a library so the installer extracts it with the rest).
    if [ -e "$ANDROID_BUILD/$abi/libturnipprobe.so" ]; then
        cp "$ANDROID_BUILD/$abi/libturnipprobe.so" "$OUT/pkg/lib/$abi/"
    fi
    # required: without it the app does not start on those phones ("libmain_v80.so not found")
    if [ "$abi" = arm64-v8a ]; then
        if [ ! -e "$ANDROID_BUILD/$abi-v80/libmain.so" ]; then
            echo "missing $ANDROID_BUILD/$abi-v80/libmain.so (the ARMv8.0 build, see above)" >&2
            exit 1
        fi
        cp "$ANDROID_BUILD/$abi-v80/libmain.so" "$OUT/pkg/lib/$abi/libmain_v80.so"
    fi
    # Adreno: Turnip and the adrenotools hooks (android/build-turnip.sh), when built
    if [ "$abi" = arm64-v8a ] && [ -e "$TURNIP_ROOT/lib/libvulkan_freedreno.so" ]; then
        cp "$TURNIP_ROOT"/lib/*.so "$OUT/pkg/lib/$abi/"
    fi
    "$TC/llvm-strip" --strip-unneeded "$OUT/pkg/lib/$abi"/*.so
done
(cd "$OUT/pkg" && zip -q -r "$OUT/base.apk" classes.dex lib)

"$BUILD_TOOLS/zipalign" -P 16 -f 4 "$OUT/base.apk" "$OUT/aligned.apk"
"$BUILD_TOOLS/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:android --key-pass pass:android \
    --out "$OUT/$APK_NAME" "$OUT/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose "$OUT/$APK_NAME"
"$BUILD_TOOLS/zipalign" -c -P 16 4 "$OUT/$APK_NAME"
python3 - "$OUT/$APK_NAME" <<'PY'
import hashlib
import pathlib
import sys
apk = pathlib.Path(sys.argv[1])
digest = hashlib.sha256()
with apk.open('rb') as source:
    for block in iter(lambda: source.read(1024 * 1024), b''):
        digest.update(block)
apk.with_suffix(apk.suffix + '.sha256').write_text(f'{digest.hexdigest()}  {apk.name}\n')
PY
ls -la "$OUT/$APK_NAME"
