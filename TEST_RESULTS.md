# Test results

Results are recorded only after execution. Full game builds and gameplay remain
pending private game inputs, validated metadata, dependencies and a device.

## Baseline observations (2026-12-03)

- `git ls-remote`: upstream reachable; checkout completed.
- Code graph indexing: successful.
- `adb devices -l`: no attached authorized device.
- `gh auth status`: not authenticated before device login.
- Native ARM64 macOS Python 3.14.6 and Git 2.54.0 available.
- SDK build tools 34.0.0, 35.0.0, 35.0.1, 36.0.0; NDK 27.0.12077973 and
  28.2.13676358 present. Android Studio provides a JBR.

## Not yet verified

Full Linux game build/runtime, complete Android compilation/linking, APK installation,
C&C asset completeness, Steam executable compatibility, every gameplay
stage, Spanish runtime presentation, save/load and performance.

## Executed implementation checks

- Latest complete source test suite: **88 tests passed** on the development Mac
  (13.925 seconds, after the historical acquisition extension).
  Includes
  synthetic provenance generation/checking, unsupported images, immutable
  reports, private destinations, app inventories, TTY/disk/entitlement workflow
  guards, mocked APK/ADB safety checks and real-JVM edition checks.
- Historical acquisition: 28 acquisition tests cover fixed manifest/filter argv,
  private partial-snapshot scope, original/seal preservation and filter resets.
  Official SteamCMD filter set/query/reset was exercised without login/download;
  authenticated historical manifest access and actual transfer remain untested.
- Shell syntax and `git diff --check`: passed at the tested revision.
- Android NDK real ARM64 smoke compile/link/strip: passed.
- Java release 11 to DEX, Android resources, alignment and APK v2/v3 signatures:
  passed for a synthetic resource-only APK. It is not a runnable game artifact.
- SDL2, FAudio, DXVK real dependency build and incremental rerun: exit 0;
  installed libraries independently inspected as ELF64 AArch64.
- All 22 native C++ runtime objects: compiled. Final link: expected failure
  (`g_recomp_table`, `g_recomp_count` absent), no placeholder substitution.
- Full frontend Java with actual SDL2 sources and Android 35: passed after
  Spanish changes and executable guard; D8 generation passed.
- Spanish locale helper: seven JVM locale cases passed; no visual device test.
- Unchanged upstream SIMD test: `OK: 0 failures (200000 iterations x 61 ops)`
  on x86_64 under Rosetta. See `RUNTIME_TESTS.md` for exact scope.
- ExportFunctions Java against synthetic interfaces: passed. Follow-up real
  Ghidra 12.2 headless analysis with a native macOS decompiler exported the exact
  three expected synthetic PE32 functions without errors. Four negative cases
  passed; process exit alone is insufficient for Ghidra script success.
- Public Steam app metadata and official client startup: passed. Account
  entitlements confirmed by owner's official client output. GA/base download
  completed (state 4, build 16096027) and 1,459 files were inventoried. A repeated
  inventory confirmed all original file names/sizes/hashes unchanged.
- Actual Steam GA input: managed generation, verification and preparation each
  exited 2 with the expected unsupported-executable diagnostic. No protected
  code was unpacked, decrypted or transformed.
- `doctor`: reports one blocking input check (game/metadata), no missing host
  build dependencies; device list remains empty.

Private compiler logs, synthetic binaries, signing fixtures and reports are
outside the repository. Public CI uses synthetic fixtures only and never
downloads or uploads proprietary content. Ubuntu CI passed for published source
revisions. Run [47154751605](https://github.com/NobleciasDaniel/spore-re-steam/actions/runs/47154751605)
at `6c61997e4ef9aef88435f09293d0f3a06f61ceb2` ended with Ubuntu passing and macOS
cancelled because the hosted ARM64 runner could not be acquired (overall failure).
The local macOS result above is independent of hosted-runner availability.
See the fork's Actions tab for current status.
