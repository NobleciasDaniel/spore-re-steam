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

- Latest complete source test suite: **108 tests passed** on the development Mac
  (16.370 seconds, after the cached-client acquisition helper).
  Includes
  synthetic provenance generation/checking, unsupported images, immutable
  reports, private destinations, app inventories, TTY/disk/entitlement workflow
  guards, mocked APK/ADB safety checks and real-JVM edition checks.
- Historical acquisition: 28 acquisition tests cover fixed manifest/filter argv,
  private partial-snapshot scope, original/seal preservation and filter resets.
  Official SteamCMD filter set/query/reset was exercised without login/download;
  the owner subsequently completed the historical download. Two actual files
  were inventoried and sealed; no test fixture contains the game executable.
- Historical edition guards: host discovery identifies the exact image as observed
  but refuses staging; the real JVM rejects all observed Steam hashes. Nine
  analysis-workflow tests verify receipt/hash identity, sealed destination guards,
  analysis-only provenance and rejection by the ordinary game-build checker.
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

The device-list observations above predate connection of the phone. The owner
subsequently authorized the SM-S948B; see DEVICE_TESTING.md for actual capability
queries. No Steam APK has been installed or game execution tested.

Private compiler logs, synthetic binaries, signing fixtures and reports are
outside the repository. Public CI uses synthetic fixtures only and never
downloads or uploads proprietary content. Ubuntu CI passed for published source
revisions. Run [47154751605](https://github.com/NobleciasDaniel/spore-re-steam/actions/runs/47154751605)
at `6c61997e4ef9aef88435f09293d0f3a06f61ceb2` ended with Ubuntu passing and macOS
cancelled because the hosted ARM64 runner could not be acquired (overall failure).
The local macOS result above is independent of hosted-runner availability.
See the fork's Actions tab for current status.

The following run, 47163278630 at `7abf24c`, also passed Ubuntu while the hosted
macOS job was cancelled without steps. Source-only CI now uses the documented
`macos-15-intel` standard runner to retain hosted macOS checks during the ARM64
capacity problem. This does not substitute for the separately recorded local
Apple Silicon build/tests. [GitHub runner labels](https://docs.github.com/en/actions/reference/runners/github-hosted-runners).

Run [47167677269](https://github.com/NobleciasDaniel/spore-re-steam/actions/runs/47167677269)
at `39d61ae` completed successfully with both Ubuntu and macOS Intel jobs.
That run predates the new static-analysis source changes; it is not their CI result.

## Actual historical-image Ghidra analysis

Ghidra 12.2 completed analysis/export of the untouched historical Steam executable:
57,629 functions, 160 thunks, 283 seconds analysis / 291.108 seconds invocation.
CSV identity, schema, unique sorted addresses, image bounds and entrypoint presence
passed. A separate read-only audit checked every function shape and found 3,103
discontiguous bodies and eight entrypoints differing from minimum body address.
The existing exporter schema was preserved; no speculative widening was applied.
Two GIF-resource errors and eight analyzer warnings are retained in the private
receipt. Completion is not proof of complete function coverage or game behavior.

## Actual historical-image translation and ARM64 objects

At source revision `1be0861`, the guarded analysis workflow generated 57,663
functions, including 34 discovered direct targets, across 253 parts and one table.
All 254 C units (530,710,261 bytes) compiled with the real NDK r28c Android ARM64
compiler, O2/TSO flags and eight jobs in 67.402 seconds. Make exited zero; all
254 objects passed ELF64 little-endian AArch64 relocatable checks independently
using header parsing and llvm-readelf. Objects total 105,489,392 bytes. Analysis
provenance and original/source hashes passed before and after compilation.
No game executable/library, APK, runtime link or execution was produced.

The generator's summary was zero unsupported instructions, but a separate audit
found 28 `RecompUnimplemented` sites across 24 functions. All 27 unique addresses
contain original INT3 instructions: 13 sites follow nonreturning calls and 14
belong to conditional paths (one appears twice). No trap was deleted. This proves
neither exception behavior nor complete indirect-call/function coverage.
See STEAM_LEGACY_ANALYSIS.md; raw game-derived C, objects and reports remain private.

[Source CI run 47168310701](https://github.com/NobleciasDaniel/spore-re-steam/actions/runs/47168310701)
passed Ubuntu and macOS Intel at the same revision, including the 99 source tests.

## Physical Vulkan initialization

Original `tools/android/vulkan_probe.c` compiled with NDK r28c, API 26,
`-O2 -Wall -Wextra -Werror` and ran on the authorized SM-S948B as ADB shell UID
2000. Exit 0 and empty stderr; instance and graphics logical-device creation
returned `VK_SUCCESS`, with a non-null queue. The Adreno 840 reported Vulkan
1.4.295. The probe requested a Vulkan 1.0 instance and submitted no GPU work;
application surfaces, SDL/DXVK, rendering and performance are not tested here.
Only the probe's own temporary binary/directory were removed, with absence
verified. See DEVICE_TESTING.md for private evidence and exact scope.

## Official cached-client acquisition

Help from the installed official SteamCMD confirmed NoPromptForPassword and
ShutdownOnFailedCommand behavior. Bounded invocations with stdin/stdout/stderr
directed to DEVNULL succeeded for the exact historical DLL manifest (five files,
3,151,760 bytes; 7.401 seconds) and C&C primary depot (one DBPF package,
98,031,459 bytes; 19.733 seconds). Both snapshots were separately inventoried and
sealed. No account details are in source or receipts; the agent did not inspect
authentication files. No DLL/game execution occurred.

The reusable helper was implemented afterward and validated with nine synthetic
tests, including process-group cleanup after timeout and early launcher exit,
unrelated-process survival, literal pinned recipes, DEVNULL/no-prompt arguments,
private/sealed/new-path guards and credential-free receipts. Those tests do not
constitute another live authentication or download. Existing interactive modes
continue to require the owner's own Terminal.

Final source revision `b6455a5` passed both hosted jobs in
[run 47171686896](https://github.com/NobleciasDaniel/spore-re-steam/actions/runs/47171686896).
The later AVF feasibility checks were read-only: they exposed protected
VM/Microdroid capabilities but did not start a Linux guest or establish a Steam
host. See STEAM_RUNTIME_OPTIONS.md for the measured limits.
