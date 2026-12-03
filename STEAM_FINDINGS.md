# Steam executable and content findings

Inspected 2026-12-03. Steam acquisition succeeded, but the acquired executables are not supported by the current static recompiler. No Steam game APK, gameplay, or device compatibility is established. Original downloads remain unchanged; detailed inventories and PE reports are private.

## Measured executable evidence

Read-only PE inspection and independent SHA-256/section-entropy calculations found:

| Executable | Version | Bytes | Entry RVA / containing section | `.text` entropy (bits/byte) |
| --- | --- | ---: | --- | ---: |
| `SporeBin/SporeApp.exe` | 1.3.0.29 | 20,626,168 | `0x14d2310` / `.bind` | 7.999988 |
| `SporebinEP1/SporeApp.exe` | 3.1.0.29 | 25,066,744 | `0x190e310` / `.bind` | 7.999987 |

Base SHA-256: `f9716458cdc232a507686dcb490e75680c514e31a5b1f33601b0dfcd05baf75d`.

Galactic Adventures SHA-256: `3010a413f9a4a05ee9c4de24756c1c94c7fb218f70cad29bcf5bc0b4abfa2466`.

Both images import `SteamAPI_Init`, `SteamAPI_Shutdown`, and `SteamApps` from `steam_api.dll`. Their preferred image base is `0x400000`; entry RVAs above must not be confused with absolute virtual addresses. Neither executable matches the upstream GOG 3.1.0.22 reference.

**Inference:** the entry section, nearly maximal code-section entropy, and Steam imports are consistent with a protected/obfuscated Steam build. They do not independently identify the exact protection algorithm. Valve documents that its wrapper checks ownership, starts Steam, and uses obfuscation. No unpacking, decryption, executable execution, or authentication substitution was performed. [Valve Steam DRM documentation](https://partner.steamgames.com/doc/features/drm).

## Why changing the hash does not solve this

The recompiler translates instructions from the on-disk executable into C before the Android build. `RecompDispatch` only resolves generated functions, recognized thunks, and implemented imports; unresolved targets fail. The loader maps PE data but is not an x86 interpreter or JIT that can execute newly materialized code. The observed images therefore cannot be accepted as directly analyzable game code merely by relaxing the hash guard or exporting a Ghidra function list.

`src/native/stubs.cpp` already contains GOG replacement Steam API imports, including constant successful initialization and ownership/DLC responses. They are not a Steam client integration and must not be used to support these Steam executables. Valve's real API requires an appropriate running client and licensed account context. [Steamworks API initialization](https://partner.steamgames.com/doc/sdk/api).

Even with an authorized analyzable image, a separate verified profile needs function metadata, helper/import addresses, runtime compatibility, and game globals/object layouts. For example, `src/native/d3d9.cpp` reads a GOG-specific game-mode global. Current Steam profiles remain unsupported.

## Creepy & Cute content

The acquired tree contains `BP1InstallScript.vdf` but lacks `bp1content`. Its installation instructions register the expected `bp1content` data directory and run the DirectX redistributable; they do not invoke an asset unpacker or copy C&C assets. The inspected `installers` files are DirectX redistributables. No separate C&C asset installer/archive was identified by filenames; existing generic `.package` names do not establish C&C completeness.

Public Steam app metadata lists optional depot `17441` for GA, while C&C app `17440` also lists primary depot `17442` and a different `17441` manifest. This is a reason to investigate the separately entitled app/depot through the authenticated official client, not evidence that extraction of DirectX CABs will restore C&C. Public depot metadata alone proves neither entitlement nor successful asset acquisition. No asset extraction or original-file changes were performed.

## Legitimate remaining routes

- A publisher-authorized directly analyzable build, accompanied by suitable permission/runtime requirements, could permit a new static profile. No such compatible Steam build was identified in the reviewed public resources. Publisher cooperation is an external dependency, not an available download asserted by this report.
- An official authentication-preserving runtime could address the execution dependency, but no compatible integration for this Galaxy Android static port has been established. [Proton](https://partner.steamgames.com/doc/steamhardware/proton) is a Windows-on-Linux route; an authenticated client with a full compatibility environment would be a separate architecture requiring its own hardware validation.
- Valve now documents ARM64/Android APK support on Steam Frame through its SteamOS environment. Those publisher deployment facilities do not establish a drop-in Steam client/authentication bridge for this Samsung port. [Steam Frame](https://partner.steamgames.com/doc/steamhardware/steamframe), [APK deployment](https://partner.steamgames.com/doc/steamhardware/steamframe/apk_upload).
- The ModAPI maintainers identify historical **Steam** GA 3.1.0.22, depot `24721`, manifest `7407510787032991484`. This is a concrete official-client acquisition candidate, not verified availability or static compatibility. Inspect an untouched, separately acquired executable before considering a new profile. [Maintainer version notes](https://launcherkit.sporecommunity.com/support/game-versions). See [STEAM_BUILD_OPTIONS.md](STEAM_BUILD_OPTIONS.md).

The owner explicitly rejected changing editions. GOG and EA-app acquisition are
outside this investigation. A more detailed source audit explains the missing
code-coherence, real-DLL and client requirements in
[AUTH_PRESERVING_ARCHITECTURE.md](AUTH_PRESERVING_ARCHITECTURE.md); current
platform/runtime evidence is in [STEAM_RUNTIME_OPTIONS.md](STEAM_RUNTIME_OPTIONS.md).

Acquisition, private inventories, guarded preparation, build portability, localization, and synthetic tests remain useful independent deliverables. Steam gameplay stays blocked on an authorized executable/runtime path and subsequent binary-specific implementation and device validation; this is not a claim that every future vendor-supported route is impossible.
