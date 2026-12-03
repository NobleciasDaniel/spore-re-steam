# Steam runtime options for the Android port

Research date: **2026-12-03**. Scope: the owner's Steam edition, local execution
on the Samsung Android device, and preservation of authentic DRM/ownership
checks. This investigation used public Valve documentation/source and existing
anonymous Steam app-info snapshots. A separately labelled follow-up also
inspected FEX's own FAQ and one community implementation's public source.
It performed no authenticated operation,
game download, SDK installation, credential inspection, or vendor contact.

**Confirmed** means directly supported by the cited source or inspected metadata.
**Inference** means an engineering conclusion from that evidence.
**Unverified** means no working implementation or applicable support statement
was established; it does not mean technically impossible.

The useful new finding is that **official Android ARM64 Steamworks libraries
exist**. They make an authentic integration worth investigating, but do not by
themselves provide the full Steam client/runtime on a Samsung phone. No complete
Steam-preserving static-recompilation route for that device was verified here.

## Official ARM64 support and its host

| Option | Confirmed support | Relevance to this project |
| --- | --- | --- |
| Steamworks SDK 1.63 or later | Android ARM64 and Linux ARM64 libraries | A real ABI integration possibility; library availability alone does not establish a phone runtime. |
| Steam Frame | ARM64 Snapdragon hardware running SteamOS, an Arch-based Linux OS | A documented local Steam host, but a different target from Samsung Android. |
| Lepton | Android applications inside a Linux container environment | Runs Android on SteamOS; the documented direction is not SteamOS inside Android. |
| Proton and FEX | Windows compatibility and x86-to-ARM64 translation on Frame | Preserves the conventional Steam execution environment in principle; not this project's static recompilation, and Spore gameplay on Frame was not tested. |

Sources: Valve's [custom-engine guide](https://partner.steamgames.com/doc/steamhardware/steamframe/engines/custom)
and [Frame compatibility architecture](https://partner.steamgames.com/doc/steamhardware/steamframe/compatibility).
The [Lepton development guide](https://partner.steamgames.com/doc/steamhardware/steamframe/adb_lepton)
starts its development container from Frame's Steam Library and distinguishes
the Linux host's ADB connection from the Android container's connection.

**Inference:** sharing an ARM64 instruction set does not supply the Linux host,
Steam service, Android container integration, or their IPC endpoints on a normal
phone. **Unverified:** a supported Valve client/service deployment providing
those interfaces to an ordinary Samsung Android APK. Valve's current
[mobile product page](https://store.steampowered.com/mobile) describes Steam
Mobile as shopping/account/Guard functionality and Steam Link as PC streaming;
neither description establishes a local desktop-game runtime. Streaming does
not satisfy this project's acceptance criteria.

## Authentic client integration, including public source

**Confirmed:** `SteamAPI_Init` needs a running Steam client, an identifiable
App ID, an owned license on the active account, a suitable app configuration,
and the same OS-user context. An App ID file supplies identification; it does
not supply these other prerequisites.
[Valve API reference](https://partner.steamgames.com/doc/api/steam_api).

The inspected official Proton revision is
`e78e12322b45bb31e95420a98d41e9aa13c2c07f` (`proton_11.0` when checked).
Its [README](https://github.com/ValveSoftware/Proton/blob/e78e12322b45bb31e95420a98d41e9aa13c2c07f/README.md)
documents ARM64 builds and explicitly says those builds cannot be used with
x86 Steam running through FEX. Therefore that particular combination must not
be presented as an already-supported shortcut.

Its [Windows-facing client bridge](https://github.com/ValveSoftware/Proton/blob/e78e12322b45bb31e95420a98d41e9aa13c2c07f/lsteamclient/steamclient_main.c#L359)
passes initialization to a Unix implementation.
The [Unix loader](https://github.com/ValveSoftware/Proton/blob/e78e12322b45bb31e95420a98d41e9aa13c2c07f/lsteamclient/unixlib.cpp#L738)
selects an architecture-specific **real** `steamclient.so`, including ARM64,
loads it, and resolves client interface/callback functions. Missing library or
exports cause failure. This is concrete evidence for ABI forwarding to Valve's
implementation, not a self-contained replacement for its authorization logic.

**Inference:** this is a useful reference for an authentic compatibility bridge.
It still leaves the phone's client host, ABI compatibility, IPC, lifecycle,
callbacks, and original protected executable startup unresolved. Merely copying
this bridge or linking an Android SDK library cannot establish successful game
startup. No Steam runtime binaries were copied into this repository or APK.

## Consumer ownership and publisher capabilities

**Confirmed:** Valve's Android deployment workflow configures an Android depot,
APK launch option, and packages granting that depot's ownership through
Steamworks App Admin.
[Official APK deployment guide](https://partner.steamgames.com/doc/steamhardware/steamframe/apk_upload).
App-management permissions belong to publisher groups; editing metadata,
uploading depots and publishing changes are separately assigned permissions.
[Steamworks account permissions](https://partner.steamgames.com/doc/gettingstarted/managing_users).

**Inference:** purchasing Spore authorizes the user's consumer entitlement; it
does not grant management of EA's App IDs or the ability to add an Android
build to those products. A developer account for another product would not
provide those app-specific permissions either. The inspected public
[SDK documentation](https://partner.steamgames.com/doc/sdk) establishes the SDK
offering, but the anonymous download page redirected to the Steamworks landing
page. SDK access, applicable SDK terms and Spore publisher permissions must not
be conflated; this research did not establish this user's SDK access or obtain
any private publisher materials.

**Confirmed:** Steam distinguishes user Web API keys from publisher keys scoped
to the publisher's apps; publisher keys belong on secure servers.
[Web API authentication](https://partner.steamgames.com/doc/webapi_overview/auth).
Valve also documents session tickets, ownership verification and OpenID identity.
[Authentication and ownership](https://partner.steamgames.com/doc/features/auth).
**Inference:** an ownership Web API result or browser sign-in cannot stand in
for the original client's execution/DRM interfaces. Adding such a check would
not itself preserve the original protected startup or produce analyzable game
code. No API key is needed for the present investigation.

Valve describes its DRM wrapper as checking ownership and starting Steam, and
allows games to combine it with other DRM.
[Steam DRM documentation](https://partner.steamgames.com/doc/features/drm).
No wrapper removal, patched checks, fabricated ownership, or extracted session
material is part of this project's proposed route.

## Existing public Spore metadata

Source: the existing official anonymous SteamCMD snapshot
`$SPORE_PRIVATE_ROOT/reports/steam-public-appinfo-20261203T161502Z.txt`.
Only non-secret app/configuration facts are reproduced here.

| App | Public branch build | Game launch target | Platform evidence |
| --- | --- | --- | --- |
| 17390, Spore | 16095569 | `SporeBin\\SporeApp.exe` | Explicit `common/oslist=windows` |
| 24720, Galactic Adventures | 16096027 | `SporebinEP1\\SporeApp.exe` | Windows executable; no `common/oslist` field in this snapshot |

**Confirmed:** both snapshots expose only the `public` branch and include
`privatebranches=1`. Neither app entry advertises an Android launch target or a
demo association in the inspected metadata. Galactic Adventures contains a
mobile-touch controller configuration; that is not an Android executable.
Older Steam Deck test metadata references different tested builds and is not
evidence of current Android or Frame compatibility.

**Inference:** no visible alternate build resolves this project's runtime/input
problem. **Unverified:** inaccessible private branches or a separate demo might
contain useful authorized content; the metadata does not establish either their
contents or the user's access. No hidden branch, password, or alternative depot
was guessed or downloaded.

## What would turn the remaining possibility into evidence

The immediate input investigation is the historical Steam build described in
[STEAM_BUILD_OPTIONS.md](STEAM_BUILD_OPTIONS.md). Separately, a genuine client
bridge with official ARM64 libraries is a runtime hypothesis. Its minimum
proof would be an original synthetic test program successfully initializing
against an authorized, real local Steam runtime on the **actual Android target**,
exercising callbacks and ownership failures without changing those checks.
Before that test can be meaningful, the runtime's supported acquisition and
deployment route and the SDK's applicable use terms must be established.

Even that proof would resolve only client integration. It would still be
necessary to demonstrate a permitted, reproducible input path for the original
protected Steam executable into the static recompiler, then implement the game
ABI and verify gameplay. This report does not claim those steps are solved.
The documented Frame path remains useful architectural evidence, but changing
the target to SteamOS hardware would not deliver the requested Samsung APK.

## Follow-up: Android compatibility research beyond Valve support

**Confirmed upstream distinction:** the [FEX project's FAQ](https://wiki.fex-emu.com/index.php?title=FAQ&oldid=824)
does not support its full Linux-emulation environment on Android, citing syscall,
filesystem and GPU differences. It separately says FEXCore can be built for
Android AArch64, and describes its Windows DLL as intended for Wine WOW64 on a
Linux-kernel host. Therefore “FEX cannot work on Android in any form” would be
too broad. This distinction does not make an entire phone runtime supported.

**Maintainer-reported, not independently reproduced:**
[`huntergdavis/steamclienttermux`](https://github.com/huntergdavis/steamclienttermux/tree/dee92b8432424e873011542e6926b12651bc823c)
reports native ARM64 Steam, Proton/FEX, Termux:X11, patched PRoot and Turnip on
an unrooted Samsung Tab S8+. Its
[Tomb Raider benchmark report](https://github.com/huntergdavis/steamclienttermux/blob/dee92b8432424e873011542e6926b12651bc823c/docs/TOMB_RAIDER_BENCHMARK.md)
contains repeated measured runs and distinguishes incomplete captures and
changed settings. These are useful local-execution claims for a different
device/game, not measurements made by this project or Valve certification.

Read-only source inspection at commit
`dee92b8432424e873011542e6926b12651bc823c` found:

- The [bootstrap lock](https://github.com/huntergdavis/steamclienttermux/blob/dee92b8432424e873011542e6926b12651bc823c/config/steam-arm64-bootstrap-lock.json)
  specifies the official `client-update.steamstatic.com` ARM64 client seed and
  hashes. No client archive was downloaded during this review.
- The [generic game launcher](https://github.com/huntergdavis/steamclienttermux/blob/dee92b8432424e873011542e6926b12651bc823c/scripts/start-steam-game.py)
  forwards an App ID to the Steam startup wrapper; that wrapper uses Steam's
  `-applaunch` route. The
  [runtime bridge](https://github.com/huntergdavis/steamclienttermux/blob/dee92b8432424e873011542e6926b12651bc823c/bin/steam-arm64-native-bwrap)
  preserves the home path used to find the genuine ARM64 client library.
- The [native launcher](https://github.com/huntergdavis/steamclienttermux/blob/dee92b8432424e873011542e6926b12651bc823c/bin/steam-arm-native)
  uses compatibility preloads, substitutes a runtime entry point, disables CEF
  sandboxing and passes a client file-verification override. These require a
  focused security/integrity review before any installation; this bounded
  inspection is not a claim that the whole stack preserves all DRM behavior.
- The [startup wrapper](https://github.com/huntergdavis/steamclienttermux/blob/dee92b8432424e873011542e6926b12651bc823c/scripts/start-steam.sh)
  reads `loginusers.vdf` and login-status logs. Running it unchanged conflicts
  with this user's restriction against inspecting authentication files. A
  candidate workflow must use owner-controlled official UI authentication and
  omit those readers. This review inspected public script text only.

**Inference:** this is a concrete potential local runtime experiment, stronger
than assuming the missing Android host is impossible. **Unverified:** Spore's
protected 32-bit startup, S26 Ultra graphics/kernel compatibility, secure
authentication handling after adaptation, gameplay and saves. No installer was
run, and no community performance claim is adopted as our test result.

This stack executes original Windows code through dynamic translation. It
could help establish authentic startup or inform a future hybrid bridge, but
does not itself provide an AOT Android APK or a static-recompiler input path.
Required proofs remain: reviewed acquisition/launcher behavior, a synthetic
authentic-client test on the target, untouched Steam Spore startup, then an
explicit account of which components remain dynamically translated versus
statically recompiled. Any proposed hybrid must be reported as such.

## Physical Samsung host check

Subsequent read-only checks on the authorized SM-S948B found Android's
virtualization-framework feature and an accessible `/apex/com.android.virt/bin/vm`.
Its `info` command reports only protected VMs, the Gunyah hypervisor, no assignable
devices and Microdroid as the only available OS. `/dev/kvm` was absent. No VM was
launched, privilege changed, distribution downloaded or authentication attempted.
These observations establish neither an ordinary Linux guest route for the
Steam client nor impossibility of every future supported host configuration.

The consulted Android 17 [custom-VM procedure](https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/tags/android-17.0.0_r1/docs/custom_vm.md)
requires root for its headless development route. That is not an available
unmodified-phone workflow in this project. Microdroid is a specialized Android
payload environment, not evidence of a ready desktop Linux Steam host.
[Microdroid architecture](https://source.android.com/docs/core/virtualization/microdroid).
Actual game-code ARM64 object compilation and native Vulkan initialization have
meanwhile succeeded, as recorded in TEST_RESULTS.md; genuine client integration
remains a separate unsolved requirement.
