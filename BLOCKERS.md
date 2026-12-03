# Blockers

| Blocker | Evidence | Next action |
| --- | --- | --- |
| Steam runtime path unsupported | Current GA3.1.0.29 has protection indicators; historical Steam3.1.0.22 now has directly analyzable bytes but retains Steam API imports; upstream uses GOG replacement API stubs | Validate historical static translation separately from genuine authentication-preserving runtime integration. See STEAM_FINDINGS.md and AUTH_PRESERVING_ARCHITECTURE.md |
| Complete game-function/exception behavior unverified | Historical analysis exports 57,629 functions and translates 57,663; 28 emitted sites correspond to original INT3, with body-shape/analyzer limitations retained | Validate original exception semantics and indirect-call coverage; object compilation does not prove runtime correctness |
| C&C integration untested | Primary17442 acquired separately and sealed; `bp1content/BoosterPack_01.package` present with DBPF header | Verify archive use and content in the eventual authenticated Steam runtime |
| Playable Steam APK unavailable | All 254 generated C units compile to ARM64 objects, but authentic Steam runtime integration and exception behavior are unverified | Resolve runtime integration before linking/packaging and testing gameplay on the now-connected phone |
| Licensing unclear | No LICENSE/COPYING in tracked upstream files | Preserve notices; no new license grant or release; clarify redistribution rights before distribution |

These are observed limits, not evidence that Steam compatibility is impossible.
Synthetic tests and build-tool smoke tests cannot establish game compatibility.

The historical Steam executable has now been acquired, inventoried and inspected;
it is still not a supported runtime image. Steamworks Android ARM64 libraries and Steam Frame do not by themselves
provide a validated client/runtime for stock Samsung Android. The owner requires
Steam; another edition is not an acceptable resolution.

Resolved: GitHub CLI authentication/fork/push; initial disk shortage (authorized
regenerable cache cleanup yielded approximately 28 GiB free before downloads);
missing host CMake/Ninja/Meson/glslang; native macOS NDK discovery; official
macOS SteamCMD startup; reported Steam entitlements for all three applications;
base/GA acquisition, exact inventory/version identification; real Ghidra export
validation and native Mac analysis tooling.

Also resolved: historical executable acquisition/analysis, its companion DLL
acquisition, C&C primary-depot acquisition, generated ARM64 object compilation,
physical phone connection and Vulkan initialization in the ADB shell context.

The computer-use tool cannot control Terminal and cannot launch the non-running
Steam desktop app in this environment. The owner initiated the official download
in their own Terminal. No credential/session files were inspected or copied.
