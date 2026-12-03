# Project plan

Acceptance requires local Steam-edition gameplay on the owner's Android phone,
including controls, rendering, sound, saves, and Galactic Adventures, with the
Mac powered off. Compilation or a menu is not acceptance.

1. Establish a fork, record upstream, audit licensing and build inputs.
2. Support macOS Android cross-compilation while retaining Linux defaults.
3. Acquire entitled Windows content through official interactive Steam tools.
4. Inventory private originals and identify exact executables and asset layouts.
5. Obtain or regenerate and validate executable-specific recompilation metadata.
6. Implement only evidence-backed edition profiles and runtime adjustments.
7. Build and verify a privately signed ARM64 APK; test on the physical device.
8. Measure performance only after correctness; document reproducibility.

Independent work continues while authentication, storage, metadata, or device
access is pending. No proprietary data, generated game code, credentials, keys,
or personal reports may enter Git. No releases or upstream PRs are authorized.

## Baseline

- Upstream: https://github.com/VinTeRuS/spore-re
- Commit: `f37ac9c70cf7eddc52e7fe9cab23b6709e2d0c5a`
- Local branch: `develop`
- Local project: `~/Developer/spore-re-steam`
- Private data: `~/Developer/spore-private`

## Current execution

Parallel responsibilities: macOS build portability; Steam acquisition;
architecture/reproducibility audit; integration, private inventories and tests.
The root engineer reviews and commits changes after synthetic tests and an
independent review. No Steam compatibility claim until actual inputs are tested.

## Steam-only investigation, resumed 2026-12-03

The owner explicitly requires their Steam edition with its protection preserved.
Another storefront's executable is not a solution. Existing GOG compatibility
remains a regression constraint, not the active acquisition or delivery route.

1. Inspect the historical Steam GA manifest identified by the ModAPI maintainers,
   using only entitlement-enforced Valve acquisition into separate private storage.
   Establish actual access, executable identity and structure before drawing any
   conclusion about static compatibility; a shared version number is insufficient.
2. Assess genuine Steam startup/client integration and code mutation requirements.
   The current static runtime lacks both; see AUTH_PRESERVING_ARCHITECTURE.md.
3. Evaluate documented ARM64 Steam/Proton/FEX and Android-specific runtime evidence
   without assuming Steam Frame support transfers to a Samsung Android phone.
   A different execution architecture requires an explicit scope decision before
   replacing the original static-port deliverable.
4. Keep pending device/gameplay and C&C verification explicit. Never treat
   source-only tests or third-party compatibility reports as this game's success.

See STEAM_BUILD_OPTIONS.md and STEAM_RUNTIME_OPTIONS.md for evidence and limits.

Historical acquisition and read-only Ghidra export have now completed. The next
concrete gate is the isolated static-analysis experiment documented in
STEAM_LEGACY_ANALYSIS.md: translate the original historical image and compile
ARM64 objects while keeping normal APK/profile activation blocked. Audit coverage
and semantics separately from actual Steam client integration.
