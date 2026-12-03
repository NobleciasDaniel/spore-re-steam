# Steam Windows content acquisition on macOS

## Verified on 2026-12-03

The official Valve macOS SteamCMD bootstrap was downloaded over HTTPS and run on
Apple Silicon macOS 26.6.2 with Rosetta already installed. `file steamcmd` reported
Mach-O x86_64; it is not a native ARM64 executable. The client self-updated to
version **1794537082**. `+quit` and anonymous metadata queries exited successfully.
A nonfatal `CIOPollingHelper` warning appeared during startup. The initial tool
validation used anonymous metadata only. Subsequently, the owner completed
interactive official-client authentication and supplied official license results
for all three apps. No private account or purchase fields were persisted.
Public metadata alone does not establish ownership or runtime compatibility.

The owner's official download of Galactic Adventures **24720** subsequently
completed: manifest state **4**, public build **16096027**, installed depots
**17441 / 17391 / 24729 / 24721**, matching the manifest IDs recorded below.
The private inventory contains **1,459 files / 6,151,061,962 bytes**. That original
installation was inventoried and sealed against further wrapper updates.
It lacks `bp1content`; the optional 17441 depot is not evidence that the dedicated
Creepy & Cute 17442 content is installed. A separate official cached-session request subsequently downloaded the dedicated
17442 depot; its one-file inventory is recorded below.

Sources:

- [Valve SteamCMD documentation](https://developer.valvesoftware.com/wiki/SteamCMD)
  describes cross-platform installation; this wiki returned an anti-bot page to
  the research tools, so the setting was also verified with the real client.
- [Valve Steamworks macOS instructions](https://partner.steamgames.com/doc/sdk/uploading)
  explicitly document the macOS SteamCMD launcher.
- [Valve depot documentation](https://partner.steamgames.com/doc/store/application/depots)
  explains depot delivery and platform configuration.
- [Official bootstrap](https://steamcdn-a.akamaihd.net/client/installer/steamcmd_osx.tar.gz),
  SHA-256 `8ecc17c8988e5acadcc78e631c48490f76150f2dfaa6cf8d7b4b67b097bd753b`.
  This pins the bootstrap only; Valve's subsequent self-update is not pinned.

## Current depot mapping

The following was obtained directly from Valve with anonymous `app_info_print`
for each app, with `@sSteamCmdForcePlatformType windows`. Refresh before future
acquisitions using `scripts/download-steam.sh --metadata`. Do not treat manifest
IDs as fixed forever or download every listed depot regardless of entitlement.

| App | Public build | Depot | Public manifest | Unpacked bytes | Notes |
| --- | --- | --- | --- | --- | --- |
| 17390 Spore | 16095569 | 17391 | 5845372279136212096 | 4170497192 | Base content |
| 17390 | 16095569 | 17441 | 8696847549725547130 | 55387487 | Optional |
| 17390 | 16095569 | 355 | 5583537944574530091 | 40983 | Additional small depot |
| 17440 Creepy & Cute | 1688576 | 17442 | 3892096300264012694 | 98031459 | Primary cache |
| 17440 | 1688576 | 17441 | 4579040720222158760 | 58428255 | Different manifest than base/GA |
| 17440 | 1688576 | 17391 | 6504940830698406585 | 4170315696 | Older base manifest |
| 24720 Galactic Adventures | 16096027 | 17391 | 5845372279136212096 | 4170497192 | Same base as 17390 |
| 24720 | 16096027 | 24721 | 7579094727935171294 | 2018458305 | Expansion content |
| 24720 | 16096027 | 24729 | 4535889480837490607 | 2267 | Primary cache |
| 24720 | 16096027 | 17441 | 8696847549725547130 | 55387487 | Optional |

Both expansion apps declare `mustownapptopurchase=17390`. Their account access
must still be checked independently. Spore advertises `SporeBin/SporeApp.exe`;
Galactic Adventures advertises `SporebinEP1/SporeApp.exe`. All three public app
records list Spanish. GA and base include shared depots. The completed GA download confirms that
current base depot 17391 was included, avoiding a separate base-app download.

**Do not run all three app updates into one directory.** Creepy & Cute references
a different base manifest and could replace newer files. The wrapper uses separate
per-app folders. If Creepy & Cute is needed, inventory its content separately;
merge only required assets into a separate preparation directory after resolving
collisions. Originals stay untouched. Do not infer DLC entitlement from shared
or optional depot listings.

## Reusable workflow

Run these commands in your own Terminal. Never enter passwords or Steam Guard
codes in chat, shell command arguments, script files, environment variables, or
agent tool sessions. The wrapper accepts no password argument. It requires an
interactive terminal on stdin, stdout, and stderr for authenticated operations
and does not capture their output. Valve may maintain its own normal client logs and authentication state;
this project does not inspect, copy, export, or manually reuse those files.

```sh
cd ~/Developer/spore-re-steam
scripts/download-steam.sh --bootstrap
scripts/download-steam.sh --metadata
scripts/download-steam.sh --session
```

At the official `Steam>` prompt:

```text
login YOUR_ACCOUNT
```

Enter the password only when Valve prompts, and complete Steam Guard there.
Then inspect your actual entitlement information:

```text
licenses_for_app 17390
licenses_for_app 17440
licenses_for_app 24720
app_info_print 24720 depots
quit
```

The `licenses_for_app` command was verified in the live client's command list.
Do not share its private account output. Select only a licensed app for download.
For a GA owner:

```sh
scripts/download-steam.sh --download 24720
```

The wrapper asks for the account name and delegates password/Guard prompts to
Valve. It configures the Windows platform, an explicit private install directory,
prints official license information, and invokes `app_update APP_ID validate`.
The wrapper does not invent an ownership check: Steam itself must authorize every
content request. A license listing alone is not treated as a parser-based grant.
Failed account access must be resolved with Steam; do not try another person's
credentials or a DRM workaround. `@ShutdownOnFailedCommand 1` requests failure
termination. Verify completion and an inventory; process exit alone is not proof
of a full, compatible game installation.

Default storage is `~/Developer/spore-private/steam/apps/APP_ID`. Set
`SPORE_PRIVATE_ROOT` to use another volume. Private storage inside any Git checkout
is rejected, including symlink aliases and linked worktrees. Controlled child write paths and mutable
installation trees also reject symlinks; a SteamCMD launcher resolving into the
repository or any other Git checkout is rejected. Metadata report names are created atomically and uniquely. The default full-app free-space guard is 15 GiB;
this is conservative acquisition headroom, **not** a measured full-build budget.
`SPORE_STEAM_MIN_FREE_GIB` can adjust it after measuring actual needs.

Repeat an interrupted `--download` with the same app to let Steam resume/validate.
Once originals have been inventoried by `inspect-game.py`, installations rooted at
`$SPORE_PRIVATE_ROOT/steam/apps/APP_ID` are sealed with a sibling marker named
`APP_ID.inventory-sealed`. It records the report path and schema outside the game
originals. The downloader refuses further updates whenever that marker exists,
including a dangling symlink marker. Use a new `SPORE_PRIVATE_ROOT` snapshot for
later Steam downloads; do not remove the marker to update inventoried originals. `validate` repairs changed downloaded files,
so never point it at modified working copies or saves. Subsequent steps must use
`inspect-game.py` / preparation tools and produce an immutable inventory containing
file hashes and the installed app/depot build information. Public metadata queries
save only anonymous metadata to the private reports directory.

## Targeted Creepy & Cute depot

When the account owns Creepy & Cute but its dedicated assets are missing, avoid
`app_update 17440`: its app mapping also references an older, approximately 4 GB
base depot. The wrapper supports exactly one reviewed app/depot pair:

```sh
scripts/download-steam.sh --metadata
scripts/download-steam.sh --download-depot 17440 17442
```

Before using the second command, inspect the refreshed anonymous metadata and
confirm that depot **17442** still has public manifest **3892096300264012694**.
The snapshot records **98,031,459 unpacked bytes**. A changed public mapping needs
review and a tested script update; the CLI accepts neither an arbitrary depot nor
an arbitrary manifest override. Confirm the owning account's 17440 entitlement
with `--session` if it has not already been checked.

The official macOS client, version 1794537082, was queried both with
`find download_depot` and with `download_depot` without arguments. Both displayed:

```text
download_depot <appid> <depotid> [<target manifestid>] [<delta manifestid>] [<destination folder>]: download a single depot
```

This confirms an explicit fifth destination argument in this client. The wrapper
passes the following command after interactive login and official license queries:

```text
download_depot 17440 17442 3892096300264012694 0 ABSOLUTE_PRIVATE_DESTINATION
```

The zero occupies the unused delta-manifest slot. The destination is
`$SPORE_PRIVATE_ROOT/steam/depots/17440/17442/3892096300264012694`. This mode does
not invoke `app_update` or use `force_install_dir`. Its default free-space guard
is **1 GiB**, providing headroom for the approximately 98 MB depot; the full-app
guard remains unchanged. The same explicit minimum environment override applies.
Valve must authorize the actual download. A fake-client PTY test verifies argument
boundaries (including spaces in the private path); the own-Terminal wrapper itself was tested synthetically. A separate official
cached-session invocation completed on 2026-12-03 in **19.733 seconds**. Its private
inventory (`reports/creepy-cute-inventory-20261203.json`) contains exactly one
**98,031,459-byte** file, `bp1content/BoosterPack_01.package`, with a DBPF header.
The destination is now inventory-sealed. This is an acquisition result, not a
claim of Android runtime support.

The sibling marker
`steam/depots/17440/17442/3892096300264012694.inventory-sealed` blocks further
writes, including when it is a dangling symlink. The acquisition wrapper honors
this marker; inventory tooling must create it after recording the downloaded
snapshot. Use a new private root for a later snapshot. Parent directories,
mutable subtrees and destinations reject symlinks or Git checkouts. Do not merge
unverified contents directly into the sealed GA original; prepare a separate
combined installation and preserve both downloaded sources.

## Historical Galactic Adventures candidate

The [Spore ModAPI Launcher Kit maintainers](https://launcherkit.sporecommunity.com/support/game-versions)
publish a Steam console command for the historical GA 3.1.0.22 candidate:
`download_depot 24720 24721 7407510787032991484`. This is community-maintainer
provenance for the candidate manifest. The owner's subsequent official-client
download confirmed access to it on 2026-12-03; that does not establish its
protection/runtime compatibility.
The project's wrapper downloads it separately for inspection; it does not follow
the page's instruction to replace the installed executable.

```sh
scripts/download-steam.sh --download-ga-legacy
```

This flag accepts **no arguments**. It fixes the app, depot and manifest above,
uses delta manifest `0`, and selects:

```text
$SPORE_PRIVATE_ROOT/steam/depots/24720/24721/7407510787032991484
```

The official SteamCMD client's help and set/query/reset behavior were inspected
without login or download. It exposes `sDepotDownloadFileFilter` (no `@` prefix)
for filename patterns. The legacy command requests `*.exe` before downloading and
resets the filter to an empty argument before `quit` on success. This requests an
**executable-only partial snapshot**, avoiding an intentional duplicate download
of roughly 2 GB of expansion assets. The resulting inventory now confirms only
two executables, with no asset archives or DLLs. This inventory measures extracted
file sizes, not network-transfer bytes. Because a
failed command may terminate before reset, normal full-app and C&C commands now
explicitly clear this filter before their downloads too; no persistence behavior
is assumed.

The wrapper keeps a conservative **4 GiB minimum** for this historical workflow.
`SPORE_STEAM_MIN_FREE_GIB` may raise that minimum but cannot lower it.
Authentication remains interactive through the official client; Valve must
authorize access to this specific historical content. A historical manifest
identifier is not evidence of account access.

A sibling `7407510787032991484.download-scope.json` records the pinned request,
source URL, partial executable-only scope and `completion_verified: false`.
It records intent, not successful acquisition. Repeating the identical recipe
preserves that record; a different or unreadable existing record requires a new
private snapshot. Symlink/Git-destination guards and the sibling
`7407510787032991484.inventory-sealed` marker apply as for other depots.

The owner completed this filtered download using official interactive
authentication on 2026-12-03. The private inventory
`reports/ga-legacy-inventory-20261203.json` records **2 files / 25,367,248 bytes**:

| Path | Bytes |
| --- | ---: |
| `SporebinEP1/SporeApp.exe` | 24,885,248 |
| `installers/DX9Redist/DXSETUP.exe` | 482,000 |

The snapshot now has its sibling inventory seal. Its original request record
still correctly records request intent with `completion_verified: false`; the
separate inventory and owner-provided official result establish acquisition.
No account name or purchase fields from that result are retained here.

Read-only PE inspection in `reports/ga-legacy-pe-20261203.json` identifies the
game executable as PE32/i386 version **3.1.0.22**, SHA-256
`99e5de9e5891421e518526080671844775198e0b6b125e8b71d54df821ce03c1`.
Its entry RVA is `0xde11e1`, within `.text`, with `.text` entropy approximately
**6.6382** and no `.bind` section. These observations differ from the newer
Steam image's protection indicators; they do not prove absence of protection.
The hash is registered only under `observed_images`, with unsupported status;
no supported recompiler profile or Android acceptance guard was changed.

The historical executable imports `SteamApps`, `SteamAPI_Init` and
`SteamAPI_Shutdown` from **`steam_api.dll`**. The executable-only snapshot does
not contain that DLL. The separately sealed current GA installation already
contains an 87,288-byte `SporebinEP1/steam_api.dll` (also present under `SporeBin`),
SHA-256 `7ac1090d725dcbd3580909d05258944aa98a6c13ba4fd3a17bd0e67e54252d06`.
A subsequent official cached-session request of `*.dll` from the same historical
manifest completed on 2026-12-03 in **7.401 seconds**. It produced **5 DLLs /
3,151,760 bytes** under the separate, now sealed private destination
`steam-legacy-runtime-snapshot/steam/depots/24720/24721/7407510787032991484`.
Both downloaded `steam_api.dll` copies have the identical SHA-256 above. The
request receipt and file inventory remain private; no account fields were copied
into the reports. No original was replaced, and no DLL was executed. Matching
bytes establish identity of those companion DLLs, not SteamAPI/Android runtime
compatibility.

The current sealed GA installation stays separate. Do not prepare this partial
snapshot as a complete game or replace any original files with it. Matching the
version label does not establish matching GOG code or Steam runtime support.
No binary translation or game launch was performed as part of this acquisition.

## Bounded cached-session acquisition

`scripts/download-steam-cached.py` supplements the own-Terminal workflow without
changing its interactive guards. It allows only two reviewed recipes:

| Recipe | App / depot / manifest | Filter | Destination relative to private root |
| --- | --- | --- | --- |
| `legacy-dlls` | 24720 / 24721 / 7407510787032991484 | `*.dll` | `steam-legacy-runtime-snapshot/steam/depots/24720/24721/7407510787032991484` |
| `creepy-cute` | 17440 / 17442 / 3892096300264012694 | Empty (entire depot) | `steam/depots/17440/17442/3892096300264012694` |

The installed official client's `help login` explicitly documents cached login
without a password argument and `@NoPromptForPassword 1`: when a password is
needed, login fails instead of prompting. `@ShutdownOnFailedCommand 1` terminates
on failed commands. The helper sets both **before** `+login ACCOUNT`, requests the
Windows platform, and sets the exact recipe's filter before `download_depot`.
It clears the filter with an empty argument after the request. A failure may
terminate before that reset, so every invocation sets its own filter explicitly.

The account name is the only login argument accepted. All three standard streams
use DEVNULL; no password, Guard code, client output or account value is captured
in receipts. The helper neither reads nor copies authentication files. Valve may
manage its own ordinary authentication state and logs. This uses only the
client's supported cached session, and Valve still enforces entitlement.

There is no password or interactive fallback. Since the documented no-prompt
setting only guarantees suppression of the password prompt, a **120-second**
default timeout also bounds network/other authentication waits; `--timeout` allows
1–1800 seconds. A new process session is created, and only that invocation's
process group is terminated and then killed on timeout/interruption. Remaining
same-group children are also cleaned up when the launcher exits. If the session
cannot authenticate, use the existing own-Terminal `--session` workflow.

```sh
# Existing successful snapshots are sealed: choose a NEW private root for a new request.
SPORE_PRIVATE_ROOT="$HOME/Developer/spore-private-next" \
STEAMCMD="$HOME/Developer/spore-private/downloads/steamcmd-macos/steamcmd.sh" \
python3 scripts/download-steam-cached.py legacy-dlls --account YOUR_ACCOUNT
```

The same command accepts `creepy-cute` instead of `legacy-dlls`. No arbitrary
app, depot, manifest, filter or destination argument exists. It requires at least
**1 GiB** free space, rejects Git/symlink paths and inventory seals, and exclusively
creates a new destination and a mode-0600 sibling `MANIFEST.acquisition-result.json`.
Existing destinations or receipts always require a new private root, even after
an interrupted attempt; this helper does not resume or overwrite originals.

The receipt records the fixed recipe, client exit status, elapsed time and timeout
status. `client_completed` only means exit zero. It always leaves
`completion_verified: false`, `inventory_required: true` and
`runtime_verified: false`: inspect actual downloaded files using `inspect-game.py`
and preserve its separate inventory before treating any transfer as verified.
For the nested DLL recipe, set `SPORE_PRIVATE_ROOT` to the nested
`steam-legacy-runtime-snapshot` root when inventorying so the existing sealing
logic recognizes its managed depot path. A partial DLL snapshot is not a game
installation, and the current Steam runtime remains unsupported.

## Fallbacks

The tested macOS client makes Linux virtualization unnecessary at present.
On Linux, install official SteamCMD and pass its absolute launcher path in
`STEAMCMD`; the same platform override and commands apply. On Apple Silicon, only
investigate Linux VM/container execution if the official macOS client fails:
confirm that the installed client and emulator support the selected CPU and do
not assume a native x86_64 Linux host. No Linux container acquisition was tested.

The existing official Steam desktop console can also be used with its normal
interactive login. Open `steam://open/console`, inspect entitlement and current
app metadata, then use the client's `download_depot` command for explicitly
licensed depots. The current SteamCMD command list confirms this syntax:

```text
download_depot APP_ID DEPOT_ID [MANIFEST_ID] [DELTA_MANIFEST_ID] [DESTINATION]
```

Desktop console download behavior has not been tested here. Confirm its own help,
destination and manifest selection before downloading. Do not copy Steam cookies,
private auth files or tokens into a separate client. Do not alter global Steam
platform configuration or reuse a user's unrelated game installation directory.
The graphical client's Windows-only Install restriction is not an ownership or
macOS acquisition blocker.

## Executed validation and remaining work

- Official bootstrap download and hash: verified.
- x86_64 macOS client startup under Rosetta: exit 0.
- Windows platform setting and anonymous live metadata for all three apps: passed.
- `licenses_for_app`, `app_info_print`, `download_depot`: present in live client help.
- `bash -n scripts/download-steam.sh`: passed.
- Twenty-eight synthetic CLI/PTY guard tests: passed; no proprietary inputs used.
  This includes redirected stderr, child symlinks, launcher links, disk thresholds,
  invalid minimum values, sealed originals, other Git checkout paths, and a fake
  client that must never run on guard failure. Depot coverage checks the exact
  pinned argv, rejects unreviewed pairs, preserves full-app argv, and blocks sealed
  or symlinked/Git depot destinations.
  Historical-candidate coverage verifies its fixed manifest, isolated path,
  executable filter/reset, four-GiB floor, scope-record preservation, and shared
  authentication/destination guards. Full-app and C&C tests verify the empty filter
  reset. Disk-boundary fixtures simulate free space; fake clients transfer no data.
- Owner-operated official authentication and entitlement checks: completed.
- GA24720 download: completed; installed state/build/depot manifests and private
  file inventory verified as described above; originals sealed.
- Targeted 17440/17442 official cached-session download: completed; one-file
  inventory and seal verified, independently of the original own-Terminal wrapper.
- Historical 24720/24721 candidate: executable-only acquisition, read-only PE
  inspection and separate DLL-only acquisition completed; originals sealed.
- Nine synthetic cached-client tests: passed, including no-prompt argv ordering,
  DEVNULL streams, new sessions, fixed recipes, sealed/Git/symlink destinations,
  exclusive creation, disk guard, secret-argument rejection, failure receipts,
  timeout/child cleanup and isolation of unrelated processes. The reusable helper
  was not used for another real download; the successful official invocations
  above preceded its implementation.
- Steam edition Android runtime/gameplay compatibility: **not established**.
