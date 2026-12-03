# Architecture

Review baseline: upstream `f37ac9c70cf7eddc52e7fe9cab23b6709e2d0c5a`, inspected 2026-12-03.
This describes the upstream implementation; build portability and preparation additions are documented separately.

## Execution pipeline

```mermaid
flowchart LR
  EXE[Private PE32 game executable] --> Analysis[Ghidra function metadata]
  Analysis --> RC[x86recomp Python / Capstone]
  EXE --> RC
  RC --> C[Private generated C]
  C --> NDK[Android NDK compiler]
  Host[C++ Win32 host] --> NDK
  NDK --> SO[ARM64 libmain.so]
  SO --> APK[Java + SDL2 Android APK]
  EXE --> Loader[PE sections / imports / TLS loader]
  Loader --> Run[Generated native execution]
  APK --> Run
  Run --> DXVK[D3D9 bridge / DXVK / Vulkan]
  Run --> Audio[DirectSound shim / SDL audio]
  Run --> FS[Windows path mapping / local game data / saves]
```

The APK runs generated ARM64 machine code locally. It still needs the exact original executable at runtime for PE sections, static data, import and TLS metadata. Having assets alone cannot replace that image. Generated C and the resulting game-bearing native binaries remain private build artifacts.

## Recompiler and guest ABI

`third_party/x86recomp/tools/recomp.py` translates each discovered x86 function to `void f_<va>(Ctx*)`. The guest context models registers, flags, x87 and SIMD state. Calls and cross-function jumps dispatch by original guest virtual address through `RecompLookup` and `RecompDispatch`. Imports dispatch to host shims. Unknown instructions produce explicit unimplemented calls; missing dispatch targets fail instead of running a general emulator.

`tools/recomp/game.py` supplies the executable and function metadata paths, hardcoded CRT helper addresses and import slots. Upstream uses GOG Galactic Adventures at preferred image base `0x00400000`. The guest's 4 GiB address space is a reserved window starting at host address `0x1000000000` (64 GiB); that is virtual address reservation, not 4 GiB of committed physical memory. `runtime.h` supplies guest memory access, with `RECOMP_TSO` ordering for ARM64. Native thread/fiber code manages guest stacks, TLS/TEB state and calls back into generated functions.

Mandatory `re/decomp/functions.csv` is absent upstream. `data_entries.py` supplements an existing CSV; it cannot create the initial analysis. See [METADATA.md](METADATA.md) for the replacement exporter and the remaining coverage limits.

## Native host

`src/native/main.cpp` initializes memory, SDL, rendering, logging and the runtime, loads `SporebinEP1/SporeApp.exe`, runs TLS callbacks and calls the game's entry point. `loader.cpp` maps PE32 sections, applies relocations when requested, replaces IAT entries with host import thunks and initializes static TLS. Upstream's loader performs limited PE validation and does not enforce the reference SHA-256.

The compatibility layer is split into `kernel32`, `msvcrt`, `user32`, `advapi32`, memory, threading and miscellaneous import implementations. It is a game-specific Win32 host, not a complete Windows environment. New executable imports need explicit implementation; successful parsing alone is insufficient. Upstream reports incomplete guest C++ exception handling.

`d3d9.cpp` translates guest COM objects/32-bit arguments to host DXVK-native interfaces. The generated method declarations in `d3d9_gen.inc` are tracked. DXVK translates D3D9 to Vulkan; patched SDL2 supplies the Android window. Vulkan 1.3 uses DXVK 2.5.3; the Vulkan 1.1 variant uses dxvk-native 1.9.2b. Current normal packaging can additionally bundle the 1.9.2 renderer for Adreno 8xx. Turnip and adrenotools are optional driver paths with hardware probing and fallback. Device-specific success cannot be inferred from the model name.

`dsound.cpp` implements buffer mixing through SDL audio, opening a 48 kHz stereo float device. `android/build-deps.sh` also builds FAudio, but the inspected native Makefile and APK packaging do not link/package it. This is a build dependency discrepancy, not proof that FAudio is required for current runtime audio.

## Android frontend and input

The application uses Java Activities and SDL, packaged directly with `javac`, D8, AAPT2, zipalign and apksigner; there is no Gradle project. `SetupActivity` checks game folders, asks Android for shared-storage access and launches `SporeActivity`. The latter selects renderer and ARMv8.0/ARMv8.2 native libraries. Packaging requires both ARM variants for arm64-v8a.

`SporeControls`, `SporeStick`, `SporeSurface`, and SDL text integration implement gestures, movement sticks, keyboard input, touchpad, stage-specific controls and settings. Native SDL input becomes Windows messages. Stage detection reads the game-mode manager at **GOG address `0x015fd8b0`**, with object offsets `0x28`, `0x14`, `0x18` and 24-byte mode records in `d3d9.cpp::UpdateGameMode`. These assumptions require separate verification for Steam even if the game starts.

## Files, locales and saves

The frontend searches app external storage `Android/data/com.sporere.game/files/game`, shared `/sdcard/Spore`, and one directory level beneath the latter. Discovery compares names without case, but some native entry/locale paths still use literal capitalization. `kernel32.cpp::HostPath` maps the guest's `C:\Game` tree to the configured game directory and matches path component case. The C++ host accepts a game directory argument or `SPORERE_GAME`; game preparation should preserve canonical top-level casing.

Required launcher files are `SporebinEP1/SporeApp.exe`, three base `Data/Spore_*.package` archives and `DataEP1/Spore_EP1_Data.package`. Upstream installation instructions also include `bp1content`. Missing C&C ownership must never be inferred from a directory requirement or worked around with fabricated files.

`advapi32.cpp` provides registry-like installation/locale values. Locale selection reads `Data/Locale`, honors `locale` configuration and follows the phone language when available. `es-es` is already selectable; Spanish game resources must actually be present. Most port UI labels are English/Russian, independent of the game's localization.

For shared game storage, saves use `Spore/UserData`, representing the guest C: drive. `PrepareUserRoot` can copy old `native_c` saves on first migration if `UserData/Users` does not exist; failure to write falls back to app storage. This is a behavior to test with disposable profiles before real saves. Device automation must never clear data, uninstall, or overwrite user saves. Logs rotate in app storage and are copied to `Spore/logs` by the frontend.

## Reproducibility and testing boundaries

The upstream source contains 92 tracked files and 96 reachable commits at the baseline. Two tracked tests exist: VFS/hash/RefPack tests (with optional private real-data coverage), and an x86-64 SIMD differential test. No tracked CI workflow or comprehensive integration harness was found. The SIMD test requires x86 intrinsics and cannot simply be treated as an ARM64-native test.

Build-time game disassembly, generated C and runtime execution have not been validated merely by this architectural review. Steam compatibility requires a verified per-binary profile, function coverage, supported imports, correct stage offsets, actual assets, and physical-device gameplay/save testing.

## Protected Steam execution follow-up

The detailed [authentication-preserving architecture assessment](AUTH_PRESERVING_ARCHITECTURE.md)
finds that generated direct calls can bypass dispatch, guest/native memory writes
do not invalidate compiled code, and allowlisted DLL handles resolve to host
stubs instead of loading genuine modules. A dynamic fallback alone would not fix
these gaps. Original initialization, client behavior and code coherence must be
preserved across every execution route. This is an implementation gap, not proof
that CPU translation inherently bypasses protection.
