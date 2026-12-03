#!/bin/bash
# Builds the third-party native libraries of the Android port for one ABI: SDL2, FAudio and DXVK (d3d9 only, SDL2
# WSI). Same script locally and on GitHub Actions; nothing here depends on the game files.
#
# Usage: android/build-deps.sh <abi: arm64-v8a | x86_64> <source dir> <install prefix>
# Needs ANDROID_NDK_HOME (or ANDROID_NDK_LATEST_HOME), cmake, ninja, meson, glslang, git.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/scripts/build-common.sh"
NDK=$(spore_ndk)
TC=$(spore_toolchain "$NDK")
export NDK

ABI=${1:?abi}
SRC=$(spore_abspath "${2:?source dir}")
PREFIX=$(spore_abspath "${3:?install prefix}")
API=26
JOBS=$(spore_jobs)

SDL2_TAG=release-2.30.9
FAUDIO_TAG=25.10
DXVK_TAG=v2.5.3
SDL2_REV=c98c4fbff6d8f3016a3ce6685bf8f43433c3efcc
FAUDIO_REV=ba876ce3be73eabd7094fa276a751ede8328b608
DXVK_REV=c707d9026f33b6ab89639f154b6ac5f6326fa037

case $ABI in
    arm64-v8a) TRIPLE=aarch64-linux-android; CPU_FAMILY=aarch64; CPU=armv8-a ;;
    x86_64) TRIPLE=x86_64-linux-android; CPU_FAMILY=x86_64; CPU=x86_64 ;;
    *) echo "unknown ABI $ABI" >&2; exit 2 ;;
esac

fetch() {  # fetch <dir> <url> <tag> <expected commit>
    [ -d "$SRC/$1" ] || git clone -q --depth 1 --branch "$3" --recurse-submodules --shallow-submodules "$2" "$SRC/$1"
    if [ "$(git -C "$SRC/$1" rev-parse HEAD)" != "$4" ]; then
        echo "Unexpected $1 source revision; expected $4 ($3). Use a fresh source directory or review the pin." >&2
        exit 1
    fi
}
mkdir -p "$SRC" "$PREFIX"
fetch SDL2 https://github.com/libsdl-org/SDL.git "$SDL2_TAG" "$SDL2_REV"
fetch FAudio https://github.com/FNA-XNA/FAudio.git "$FAUDIO_TAG" "$FAUDIO_REV"
fetch dxvk https://github.com/doitsujin/dxvk.git "$DXVK_TAG" "$DXVK_REV"

# Android patches (android/patches/<project>-*.patch), applied once.
for proj in SDL2 FAudio dxvk; do
    for p in "$ROOT/android"/patches/"$(printf '%s' "$proj" | tr '[:upper:]' '[:lower:]')"-*.patch; do
        [ -e "$p" ] || continue
        if git -C "$SRC/$proj" apply --check "$p" 2>/dev/null; then
            git -C "$SRC/$proj" apply "$p"
            echo "applied $(basename "$p")"
        elif ! git -C "$SRC/$proj" apply --reverse --check "$p" 2>/dev/null; then
            echo "Patch does not apply and is not already applied: $p" >&2
            exit 1
        fi
    done
done

CMAKE_ANDROID=(-G Ninja -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" -DANDROID_ABI="$ABI"
               -DANDROID_PLATFORM=android-$API -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PREFIX"
               -DCMAKE_PREFIX_PATH="$PREFIX" -DCMAKE_FIND_ROOT_PATH="$PREFIX")

# SDL2 (also installs SDL2.pc, which DXVK's meson build looks up).
cmake -S "$SRC/SDL2" -B "$SRC/build/SDL2-$ABI" "${CMAKE_ANDROID[@]}" -DSDL_STATIC=OFF -DSDL_TEST=OFF
cmake --build "$SRC/build/SDL2-$ABI" -j "$JOBS"
cmake --install "$SRC/build/SDL2-$ABI"

# FAudio on SDL2.
cmake -S "$SRC/FAudio" -B "$SRC/build/FAudio-$ABI" "${CMAKE_ANDROID[@]}" -DBUILD_SDL3=OFF -DBUILD_SHARED_LIBS=ON \
      -DSDL2_DIR="$PREFIX/lib/cmake/SDL2"
cmake --build "$SRC/build/FAudio-$ABI" -j "$JOBS"
cmake --install "$SRC/build/FAudio-$ABI"

# DXVK native, d3d9 only.
CROSS=$SRC/build/android-$ABI.cross
cat > "$CROSS" <<EOF
[binaries]
c = '$TC/$TRIPLE$API-clang'
cpp = '$TC/$TRIPLE$API-clang++'
ar = '$TC/llvm-ar'
strip = '$TC/llvm-strip'
pkg-config = 'pkg-config'

[properties]
pkg_config_libdir = '$PREFIX/lib/pkgconfig'
needs_exe_wrapper = true

[host_machine]
system = 'android'
cpu_family = '$CPU_FAMILY'
cpu = '$CPU'
endian = 'little'
EOF
[ -f "$SRC/build/dxvk-$ABI/build.ninja" ] ||
meson setup "$SRC/build/dxvk-$ABI" "$SRC/dxvk" --cross-file "$CROSS" --buildtype release --prefix "$PREFIX" \
      -Denable_d3d9=true -Denable_d3d8=false -Denable_d3d10=false -Denable_d3d11=false -Denable_dxgi=false \
      -Ddxvk_native_wsi=sdl2
ninja -C "$SRC/build/dxvk-$ABI" -j "$JOBS"
ninja -C "$SRC/build/dxvk-$ABI" install

echo "installed to $PREFIX:"
find "$PREFIX" -name "*.so" | sort
