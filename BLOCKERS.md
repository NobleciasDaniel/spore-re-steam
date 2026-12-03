# Blockers

| Blocker | Evidence | Next action |
| --- | --- | --- |
| Private game inputs downloading | Official app 24720 acquisition in progress; installation not yet marked complete | Wait for Valve completion, then inventory immutable originals |
| Recompilation metadata absent | `re/decomp/functions.csv` and referenced Ghidra exporter absent from upstream | Obtain metadata with provenance or independently regenerate and validate it |
| Steam executable unsupported | Only exact GOG SHA-256 and fixed addresses configured | Inventory legally acquired Steam executables; analyze without bypassing authentication or DRM |
| Physical device unavailable | `adb devices -l` lists no devices | Owner connects and authorizes the target phone |
| Licensing unclear | No LICENSE/COPYING in tracked upstream files | Preserve notices; no new license grant or release; clarify redistribution rights before distribution |

These are observed limits, not evidence that Steam compatibility is impossible.
Synthetic tests and build-tool smoke tests cannot establish game compatibility.

Resolved: GitHub CLI authentication/fork/push; initial disk shortage (authorized
regenerable cache cleanup yielded approximately 28 GiB free before downloads);
missing host CMake/Ninja/Meson/glslang; native macOS NDK discovery; official
macOS SteamCMD startup; reported Steam entitlements for all three applications.

The computer-use tool cannot control Terminal and cannot launch the non-running
Steam desktop app in this environment. The owner initiated the official download
in their own Terminal. No credential/session files were inspected or copied.
