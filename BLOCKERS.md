# Blockers

| Blocker | Evidence | Next action |
| --- | --- | --- |
| Steam executable/runtime path unsupported | Downloaded GA3.1.0.29 has `.bind` entry, near-maximal `.text` entropy and Steam imports; upstream uses GOG replacement API stubs | Inspect the historical Steam GA manifest through the official client; separately evaluate genuine authentication-preserving runtime integration. See STEAM_BUILD_OPTIONS.md, STEAM_RUNTIME_OPTIONS.md and AUTH_PRESERVING_ARCHITECTURE.md |
| Game-specific recompilation metadata absent | Original `functions.csv` not published; replacement exporter verified with real Ghidra only on synthetic PE32 | Analyze a legitimate compatible image and validate function coverage; do not analyze obfuscated bytes as if they were known game code |
| C&C asset completeness | Optional17441 downloaded but `bp1content` absent; separately owned17442 not yet acquired | Retrieve only the authorized missing depot, avoiding the older duplicated base |
| Physical device unavailable | `adb devices -l` lists no devices | Owner connects and authorizes the target phone |
| Licensing unclear | No LICENSE/COPYING in tracked upstream files | Preserve notices; no new license grant or release; clarify redistribution rights before distribution |

These are observed limits, not evidence that Steam compatibility is impossible.
Synthetic tests and build-tool smoke tests cannot establish game compatibility.

The historical Steam manifest is a new concrete lead, not an acquired or supported
image. Steamworks Android ARM64 libraries and Steam Frame do not by themselves
provide a validated client/runtime for stock Samsung Android. The owner requires
Steam; another edition is not an acceptable resolution.

Resolved: GitHub CLI authentication/fork/push; initial disk shortage (authorized
regenerable cache cleanup yielded approximately 28 GiB free before downloads);
missing host CMake/Ninja/Meson/glslang; native macOS NDK discovery; official
macOS SteamCMD startup; reported Steam entitlements for all three applications;
base/GA acquisition, exact inventory/version identification; real Ghidra export
validation and native Mac analysis tooling.

The computer-use tool cannot control Terminal and cannot launch the non-running
Steam desktop app in this environment. The owner initiated the official download
in their own Terminal. No credential/session files were inspected or copied.
