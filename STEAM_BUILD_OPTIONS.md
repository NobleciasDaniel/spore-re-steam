# Steam build options and external requirements

Reviewed on 2026-12-03. Scope: the user's purchased **Steam** edition, including
Galactic Adventures. No GOG executable substitution, protection removal,
authentication-file access, external messages, or additional game-binary download
was performed for this investigation. Existing edition guards remain intact.

## What Steam currently advertises

The completed anonymous SteamCMD app-info capture
`steam-public-appinfo-20261203T161946Z-9lt0y2l5.txt` in the private reports directory
contains the following public branches. This is publisher metadata distributed
by Valve; it does not prove account entitlements or runnable Android compatibility.

| App | Public build ID | Public branch update, UTC | Visible alternate branch |
| --- | --- | --- | --- |
| 17390 — Spore | 16095569 | 2024-10-23 18:00:50 | None |
| 17440 — Creepy & Cute | 1688576 | 2017-03-20 16:58:41 | None |
| 24720 — Galactic Adventures | 16096027 | 2024-10-23 18:02:27 | None |

Each app also advertises `privatebranches = 1`. Their names, access conditions and
contents are not available in this anonymous capture. Do not infer either that
there are no private builds or that an owner is entitled to them.

Galactic Adventures' public depot entries in that capture are:

| Depot | Public manifest | Uncompressed bytes | Note |
| --- | --- | --- | --- |
| 17391 | 5845372279136212096 | 4170497192 | Base content included in the app's depot metadata |
| 17441 | 8696847549725547130 | 55387487 | Marked optional; ownership must be checked separately |
| 24721 | 7579094727935171294 | 2018458305 | Galactic Adventures content |
| 24729 | 4535889480837490607 | 2267 | Small auxiliary depot |

The app's configured executable is `SporebinEP1\SporeApp.exe`; its installation
directory is `spore`. Neither manifest IDs nor build IDs identify executable
bytes by themselves. Retain an inventory/hash report from the actual authorized
download before any compatibility work.

Valve documents public and private beta branches and publisher-controlled
password access. Users can select offered branches in Steam's game properties;
this is a distribution mechanism, not a way to gain access to unlicensed content.
No alternate public Spore branch was found here.
[Steamworks branch documentation](https://partner.steamgames.com/doc/store/application/branches).

## Routes worth distinguishing

### 1. Current public Steam build

This is the primary route. Acquire only licensed Windows content using the
official client and the existing interactive workflow. Inventory the untouched
executable, then assess it as its own binary profile. Needed evidence includes
function metadata for the exact image, imports and initialization requirements,
address-specific host hooks, and a legitimate way to preserve required ownership
or platform initialization on the target runtime. Same game assets or a matching
product-version string do not establish identical code addresses.

The project's completed acquisition already satisfies the current-build
acquisition step: `PROGRESS.md` records app 24720 build 16096027 and its matching
depots, owner-confirmed entitlements, an unchanged inventory, and GA version
3.1.0.29. Its separate read-only PE assessment found a `.bind` entrypoint and
high-entropy `.text`; the protected-image path remains blocked. This document
does not reset those completed steps or require another full current download.

If the executable's protected representation prevents the existing static
pipeline from analysing the necessary code without altering protection, stop
that dependent path and seek a publisher-supported build or authorization.
This is a constraint on the current implementation, not proof that all future
Steam compatibility is impossible.

### 2. A historical Steam build — acquired and statically translated

The ModAPI Launcher Kit maintainers document Steam Galactic Adventures
`3.1.0.22` as a supported version for their mod tools and identify depot `24721`,
historical manifest `7407510787032991484`, under app `24720` as the earlier Steam
version. Their current version list also includes `3.1.0.29` from October 2024.
This is first-party documentation for that community project's compatibility
claims, **not EA/Valve support for this Android port**. The site explicitly
states that its tools are unofficial.
[Maintainer version notes](https://launcherkit.sporecommunity.com/support/game-versions).

The maintainers' `GameVersion.cs`, pinned here to commit
`e1753cf011b93f01319a25f4f0dea1490b0ed448`, classifies the March 2017 Steam and
GOG versions together and expects a file size of **24,885,248 bytes**. It
separately classifies the October 2024 Steam executable at **25,066,744 bytes**
and explicitly identifies SteamStub protection for that newer version. Its
large-address-awareness compatibility check rejects the newer Steam version,
not the March 2017 category. This strengthens the case for inspecting the older
official Steam file; it does **not** establish that its bytes match GOG or that
it has no ownership/protection requirement. File size is not a secure identity.
[Pinned maintainer classification source](https://github.com/Spore-Community/ModAPI-Launcher-Kit/blob/e1753cf011b93f01319a25f4f0dea1490b0ed448/ModAPI.Common/GameVersion.cs).

No SHA-256 or PE import listing for the historical executable was found in the
reviewed maintainer version/classification sources. The source groups versions
by size, not a cryptographic hash. The subsequent independently acquired original
now supplies those measurements in STEAM_FINDINGS.md.

Follow-up acquisition through the official client succeeded for the owner's
account. The measured SHA-256 is
`99e5de9e5891421e518526080671844775198e0b6b125e8b71d54df821ce03c1`.
Ghidra exported 57,629 functions; an isolated analysis workflow translated 57,663
functions and compiled all 254 generated C units to Android ARM64 objects.
Protection/runtime behavior, complete coverage and gameplay remain unverified.
A `3.1.0.22` Steam executable must not be
treated as the existing GOG `3.1.0.22` profile merely because its version matches.
Preserve historical files in a new private directory rather than replacing
the current originals. No unofficial replacement executable is a substitute.

#### Avoiding a redundant full-depot download

The installed official macOS SteamCMD, version `1794537082`, was queried using
its own `help`/`find` commands without logging in or downloading game content.
It reports this command signature:

```text
download_depot <appid> <depotid> [<target manifestid>] [<delta manifestid>] [<destination folder>]
```

It also exposes **`sDepotDownloadFileFilter` with no `@` prefix**, documented as
restricting downloads to matching files, with `*.exe;*.dll` as its example.
Setting it to `*.exe`, querying it, and resetting it to the empty string all
succeeded in a help-only session. The exact transcript is the private report
`steamcmd-historical-filter-help.txt`. Download filtering itself was not yet
tested in that help-only session. The subsequent actual download confirmed two
executable files totaling 25,367,248 bytes, without the full expansion assets.

Thus an authenticated official-client acquisition can set `*.exe` before the
pinned historical depot request and use a fresh private destination. This
limits the request to executables rather than the roughly 2 GB depot assets,
assuming the documented filter applies to that request. Restore the empty
filter after the operation; do not rely on undocumented persistence behavior.
The result must be labeled a **partial analysis snapshot**, not a playable
installation. Never overlay it on the sealed current download.

No dedicated network `download_depot_manifest` command was found. The visible
`manifest_dump` command accepts an existing local manifest file and cannot prove
new server-side access. A deliberately nonmatching filename filter could be a
metadata-only access probe, but that behavior remains unverified; it must not
be described as a proven official manifest-only API. A filtered executable
request provides the actual original bytes needed for structural assessment
while avoiding a full asset redownload. All requests must retain normal Valve
entitlement and manifest-access checks.

### 3. Publisher-provided compatibility or legacy Steam branch

EA could choose to expose an appropriate branch, provide access to an existing
private build, or authorize a compatibility project with sufficient build
resources. That requires an actual publisher response; no suitable offered
branch, authorization, or development binary has been established here.

Valve's DRM documentation describes publisher-side wrapping and compatibility
settings. Those are choices made by a publisher uploading its own executable;
they are not consumer configuration switches for converting a downloaded game
into an Android-compatible build. A Steam build's platform requirements must be
assessed from the real binary and supported interfaces, not guessed from generic
Steam documentation.
[Steamworks DRM documentation](https://partner.steamgames.com/doc/features/drm).

EA's official legacy patch page says Patch 5.1 was available through Steam, but
its EADM-era instructions provide no current alternate branch, executable hash,
or native-Android support. The page does not establish that applying an old
patch to a current Steam installation is supported. No patch was downloaded or
applied.
[Official Spore patch page](https://www.spore.com/patch).

### 4. EA account assistance is not a Steam port solution

EA community managers have directed Steam purchasers with registration or code
problems to official support with proof of purchase. That is a legitimate
account-support route, but the referenced replies do not promise a particular
executable, an Android port, or access to every expansion. Obtaining an EA-app
edition would also change the source edition, so it is not being pursued under
the Steam-only requirement.
[EA registration response](https://forums.ea.com/discussions/other-ea-games-en/registration/10533376),
[EA Steam-purchase support response](https://forums.ea.com/discussions/other-ea-games-en/how-to-transfer-game-from-steam-to-ea-apps/10514033).

## Upstream issue evidence

Public issue searches across open and closed issues for `Steam`, `DRM`,
`SteamStub`, `protection`, and `functions.csv` found one Steam mention, in
[issue 1](https://github.com/VinTeRuS/spore-re/issues/1#issuecomment-6883995264).
The reporter asks why the port needs GOG instead of Steam. The maintainer's
subsequent replies address save-file ownership and driver problems; they do not
provide a Steam recompilation profile, protection integration, or a supported
alternate Steam build. The other queries returned no matches at review time.
This limited search result is not a claim about private conversations or every
possible future upstream change. No issue or message was submitted.

## Source CI observation

The latest run observed was
[47154751605](https://github.com/NobleciasDaniel/spore-re-steam/actions/runs/47154751605)
for commit `6c61997e4ef9aef88435f09293d0f3a06f61ceb2`:

- Ubuntu synthetic-tests: **success**.
- macOS synthetic-tests: **cancelled**, without executing the tests.
- Overall run: **failure**.

The macOS check annotation reports that a hosted runner could not be acquired
after repeated attempts and notes macOS ARM64 capacity constraints. This is an
infrastructure failure, not a failing macOS test assertion. Local macOS results
remain separate from hosted CI results. This snapshot is not a live status claim.

## Remaining external requirements

- Account-authorized access to any additional historical manifest or private
  branch selected for investigation. Current-app entitlements and the public
  GA download have already been confirmed separately; anonymous metadata alone
  would not satisfy either requirement.
- A supported Steam executable/profile combination, established from untouched
  authorized files rather than GOG substitution or reference-hash edits.
- Any publisher-provided branch access or authorization needed for a blocked
  protected-image path. No publisher cooperation is assumed.
- Matching function metadata and verified runtime integration, followed by
  actual Samsung device gameplay, graphics, controls and save/load tests.

The historical Steam manifest is a concrete additional research route. It is
not yet a working build, a proven protection-free image, or evidence that the
definition of done has been met.
