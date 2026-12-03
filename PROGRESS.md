# Progress

## 2026-12-03

- Read the owner's full project brief; created the local checkout and private
  storage directories. Recorded upstream in PLAN.md.
- Indexed the code graph and began parallel architecture, acquisition and build
  portability work.
- Host: macOS 26.6.2, Apple Silicon arm64, 48 GiB RAM, 16 logical CPUs.
- Android SDK and NDK r27/r28c are present; no authorized ADB device is connected.
- Installed GitHub CLI 2.101.0. CLI authentication is pending owner interaction;
  the GitHub connector identifies the account but has no fork creation method.
- Initial free space was approximately 2.4 GiB. Homebrew automatically cleaned
  cached packages during CLI installation, leaving approximately 6.4 GiB. Further
  installations disable automatic cleanup. The owner will free additional space.
- Confirmed missing function metadata and no explicit upstream license file.
- Full compilation, Steam executable compatibility and gameplay are unverified.

## Completed independent milestones

- Created https://github.com/NobleciasDaniel/spore-re-steam and pushed reviewed
  source commits to `develop`; upstream remains unchanged. No release or PR.
- Official SteamCMD macOS x86_64 runs under Rosetta. Windows depot metadata was
  queried from Valve. Owner-provided client output confirms all three app
  entitlements; no personal purchase/account fields were saved to source.
- Download of app 24720 is in progress in the private per-app destination.
- Authorized disk cleanup removed only regenerable npm/pip caches and Gradle
  8.13/8.11.1 caches after checking no Gradle daemon was active. Free space rose
  from about 8.3 to 28.2 GiB before subsequent downloads. Project sources and
  their installed dependencies were left intact.
- Actual SDL2, FAudio and DXVK libraries built for Android ARM64. All 22 runtime
  C++ units compiled; final link correctly fails on absent generated tables.
- Original SIMD test ran via Rosetta: 200000 iterations x 61 operations, zero
  failures. This is not an ARM64 device runtime result.
- Private inspection, edition guards, preparation, source provenance and
  non-destructive device tools implemented with synthetic tests.
- Spanish Java frontend compiled with actual SDL2 and Android 35; DEX generated.
- Android now checks exact executable identity asynchronously before launch.
- Official Ghidra/JDK acquisition and real synthetic PE analysis validation are
  in progress. No claim of actual game metadata generation yet.
- Source-only CI configured for Ubuntu and macOS; first run pending.

## Acquired Steam build and analysis result

- Steam completed app 24720, public build 16096027, with installed depots 17391,
  17441, 24721, 24729 matching the queried public manifests.
- Inventoried 1,459 files (6,151,061,962 bytes). Originals were sealed against
  wrapper updates and a repeated hash inventory confirmed they stayed unchanged.
- Read-only PE inspection identified base 1.3.0.29 and GA 3.1.0.29. Exact hashes
  are recorded as unsupported observed editions, never supported profiles.
- Independent analysis confirmed `.bind` entrypoints and nearly maximal `.text`
  entropy. The existing GOG API replacements are not Steam authentication.
- Managed generation, verification and preparation all rejected the actual
  unsupported GA executable as intended; no protected code was transformed.
- Ghidra 12.2, private native Temurin 25 and built macOS native components now
  export the expected three synthetic PE32 functions using real Ghidra APIs.
- Ubuntu source-only CI passed. Hosted macOS remains queued; local macOS tests
  and real build-tool/dependency checks have completed.
- Latest full local source suite: 83 tests passed. Host CPU independently
  confirmed as Apple M4 Max; private environment-version report recorded.
- Added whitelisted C&C depot-only acquisition to avoid downloading the older
  duplicated base; 23 acquisition tests include exact official argument checks.
