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
- Ubuntu source-only CI passed. Run 47154751605 later ended with macOS cancelled
  because no hosted ARM64 runner could be acquired; local macOS tests and real
  build-tool/dependency checks have completed. This was a runner-capacity failure,
  not a reported macOS test assertion failure.
- Latest full local source suite: 83 tests passed. Host CPU independently
  confirmed as Apple M4 Max; private environment-version report recorded.
- Added whitelisted C&C depot-only acquisition to avoid downloading the older
  duplicated base; 23 acquisition tests include exact official argument checks.

## Steam-only follow-up

- The owner explicitly rejected changing editions. Updated PLAN.md to retain
  Steam acquisition/protection as the active route, with existing GOG support
  only a regression constraint.
- Source audit identified missing runtime code invalidation, direct-call checks,
  real DLL loading and client integration. Recorded proposed tests separately
  from executed evidence in AUTH_PRESERVING_ARCHITECTURE.md.
- Confirmed official Android ARM64 Steamworks libraries and Proton's real-client
  bridge, while documenting the Steam Frame/SteamOS host requirement. Reviewed a
  community Android runtime's public source, including authentication-file readers
  and launcher integrity changes that prevent using it unchanged under this brief.
  No community launcher or installer was executed. See STEAM_RUNTIME_OPTIONS.md.
- Identified a concrete historical Steam GA manifest from ModAPI maintainers.
  Their source distinguishes the 2017 executable from the Steam 2024 protected
  build; no historical hash or compatibility claim is accepted without an actual
  Valve-authorized download and private inspection. See STEAM_BUILD_OPTIONS.md.
- Added --download-ga-legacy with a fixed candidate manifest and official *.exe
  file filter, separate private partial snapshot, request provenance, seal checks
  and explicit filter reset for subsequent workflows. No historical content has
  been acquired yet. Official client help/filter configuration was verified
  without authentication; actual filtered transfer remains pending.
- Rechecked approximately 18 GiB free and no ADB device. Steam desktop was launched,
  but computer-use capture failed for the active client; Terminal control remains
  unavailable. Interactive authenticated acquisition still requires the owner's
  Terminal or a working official client UI.
- Full local source suite after the acquisition extension: 88 tests passed in
  13.925 seconds, including 28 acquisition tests. No Steam gameplay or historical
  manifest access is inferred from synthetic client fixtures. Requested the
  owner-run official historical acquisition while independent review continued.
