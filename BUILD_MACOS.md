# Building Android on Apple Silicon macOS

Status: host discovery, an Android ARM64 compiler smoke test, JDK-to-DEX,
resource packaging/signing, and actual SDL2/FAudio/DXVK ARM64 dependency builds
are verified on macOS. All three installed shared libraries were checked as
ELF64 AArch64. A complete game build is **not verified**: private executable
input and edition-specific function metadata are still required.
This document describes cross-compilation to Android, not a native macOS game.

The 22 native runtime C++ translation units also compiled successfully for
Android ARM64 against these dependencies. Final linking failed as expected on
the missing generated `g_recomp_table` and `g_recomp_count` symbols. No dummy
implementation was substituted, and no functional `libmain.so` or game APK was
produced.

## Toolchain

- Android NDK `28.2.13676358` (r28c) is the reproducible default. Override with
  `ANDROID_NDK_HOME` or `NDK`; an override is a different, unverified toolchain.
- SDK build tools `36.0.0`, platform `android-35`; override `BUILD_TOOLS` and
  `PLATFORM_JAR` explicitly if needed.
- JDK 11 or newer. `JAVA_HOME` wins. On macOS the scripts check `java_home`, then
  Android Studio's bundled JBR without changing global shell configuration.
- Python 3, Git, CMake, Ninja, Meson, pkg-config, glslang, and zip. Turnip also
  requires Bison, Flex, Mako and PyYAML. Use a project virtual environment for
  Python dependencies. SDK-installed CMake/Ninja may be added to this shell's PATH.

`scripts/build-common.sh` discovers the SDK from `ANDROID_HOME`, then
`ANDROID_SDK_ROOT`, then `~/Library/Android/sdk` (macOS) or `~/Android/Sdk`
(Linux). NDK precedence is `NDK`, `ANDROID_NDK_HOME`,
`ANDROID_NDK_LATEST_HOME`, then the pinned SDK NDK. NDK host directories are
selected by operating system and architecture. The r28c `darwin-x86_64` tools
installed on the development Mac are universal binaries containing arm64, so
their directory name does not require Rosetta. Linux x86_64 retains its original
directory. Unsupported hosts fail with a diagnostic rather than selecting an
incorrect compiler.

Paths with spaces work in shell discovery and Java packaging; the upstream
native GNU Make rules do not fully support spaces in source/dependency paths.
Use paths without spaces for the build checkout and native dependencies.

## Private inputs and build commands

Keep original game inputs, generated game code, keystores, and artifacts private.
Use the inspection/preparation workflow documented in `STEAM_COMPATIBILITY.md`
before invoking the recompiler. Do not change the reference hash to make a
different executable appear supported. Missing `re/decomp/functions.csv` must
be resolved with valid metadata for the exact executable before compilation.

Example dependency paths (these contain no downloaded Steam authentication):

```sh
export ANDROID_HOME="$HOME/Library/Android/sdk"
export ANDROID_NDK_HOME="$ANDROID_HOME/ndk/28.2.13676358"
export DEPS_ROOT="$HOME/Developer/spore-private/build-inputs/android-deps"
export SDL_SRC="$HOME/Developer/spore-private/build-inputs/android-deps-src/SDL2"
export JOBS=8
android/build-deps.sh arm64-v8a "$(dirname "$SDL_SRC")" "$DEPS_ROOT/arm64-v8a"
```

The upstream dependency tags remain SDL2 `release-2.30.9`, FAudio `25.10`, and
DXVK `v2.5.3`. `build-deps.sh` verifies their resolved commits, respectively
`c98c4fbff6d8f3016a3ce6685bf8f43433c3efcc`,
`ba876ce3be73eabd7094fa276a751ede8328b608`, and
`c707d9026f33b6ab89639f154b6ac5f6326fa037`.
Git submodule revisions follow each pinned superproject. Full bit-for-bit
reproducibility also depends on host build-tool versions and environmental inputs.
Existing source directories are reused after checking HEAD; do not mix revisions
or hosts in one dependency build directory. Patch
application now distinguishes already-applied patches from errors. DXVK build
output is reused for incremental builds instead of deleted on each invocation.

The first verified dependency build and an incremental rerun used the native
Apple Silicon NDK compiler with `JOBS=8`. Source, build products and installed
libraries occupied approximately 186 MiB together in this checkout. This is a
dependency-only observation, not an estimate for generated game code or Turnip.
Observed host tools: CMake 4.4.3, Ninja 1.13.2, Meson 1.12.0, glslang 16.6.0,
pkg-config 3.0.7, and Android Studio JBR javac 21.0.6 (Java release target 11).

After generating private C code with matching metadata, build both required CPU
variants (APK packaging requires the ARMv8.0 fallback as well):

```sh
make -C src/native -j"$JOBS" PLATFORM=android \
  DEPS="$DEPS_ROOT/arm64-v8a" DXVK="$(dirname "$SDL_SRC")/dxvk"
make -C src/native -j"$JOBS" PLATFORM=android ARM_ARCH=armv8-a \
  OUT=../../build/android/arm64-v8a-v80 \
  DEPS="$DEPS_ROOT/arm64-v8a" DXVK="$(dirname "$SDL_SRC")/dxvk"
```

Packaging needs a local Android debug keystore. If none exists, create a new one
outside the repository (never overwrite an existing key):

```sh
mkdir -p "$HOME/.android"
test -e "$HOME/.android/debug.keystore" || keytool -genkeypair \
  -keystore "$HOME/.android/debug.keystore" -storepass android -keypass android \
  -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
  -dname 'CN=Android Debug,O=Android,C=US'
android/build-apk.sh arm64-v8a
```

The password above is only for a disposable standard debug key. The script is
not a release-signing workflow. It verifies the resulting signature and ZIP
alignment and writes `build/apk/spore.apk.sha256`. Do not publish a generated
APK automatically. A build is experimental until physical gameplay and save
tests pass.

Set `APK_OUT` to a dedicated private output directory to keep all packaging
intermediates and APKs outside the repository. Its upstream-compatible default
is `build/apk`. Cleanup refuses root/home/source directories (including resolved
symlinks); `APK_NAME` must be a simple file name.

## Verification

```sh
python3 -m unittest discover -s tests -p 'test_build_portability.py' -v
bash scripts/build-common.sh toolchain
bash scripts/toolchain-smoke.sh
```

Synthetic tests cover Darwin arm64/universal tool selection, Linux x86_64
selection, unsupported hosts, missing inputs, overrides, spaces in discovery
paths, and Bash syntax. They do not establish a Linux full-build result.
`JOBS` defaults to at most eight workers to limit memory pressure from generated
translation units; tune only after measuring memory use. No dependency download
or full build should start before adequate disk space is available.

`toolchain-smoke.sh` reproduces the real compiler, Java/DEX, resources and signing
checks using synthetic inputs only. Evidence goes into a fresh private directory
under `SPORE_PRIVATE_ROOT/artifacts`, and the disposable signing key is removed
on exit. Its resource-only APK is deliberately not runnable; never install or
present it as a game build. The smoke test needs no game data or device.

## Historical Steam analysis experiment

The separate workflow in [STEAM_LEGACY_ANALYSIS.md](STEAM_LEGACY_ANALYSIS.md)
requires the exact historical Steam executable and a validated private Ghidra
receipt. It has generated real game-derived C and compiled all 254 units to
Android ARM64 objects on the M4 Max. It does not enable `make android`, normal
APK packaging, a runnable Steam profile or the GOG host's Steam replacements.
Artifacts and reproducibility receipts stay outside Git. Genuine Steam client
integration and original runtime/exception behavior remain separate gates.
