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
