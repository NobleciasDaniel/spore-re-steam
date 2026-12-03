# Steam Windows content acquisition on macOS

## Verified on 2026-12-03

The official Valve macOS SteamCMD bootstrap was downloaded over HTTPS and run on
Apple Silicon macOS 26.6.2 with Rosetta already installed. `file steamcmd` reported
Mach-O x86_64; it is not a native ARM64 executable. The client self-updated to
version **1794537082**. `+quit` and anonymous metadata queries exited successfully.
A nonfatal `CIOPollingHelper` warning appeared during startup. No game files have
been downloaded, no account was authenticated, and account entitlements remain
unknown. Public metadata does not establish ownership or runtime compatibility.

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
records list Spanish. GA and base include shared depots; downloading owned GA
first should avoid an unnecessary separate base download. This is a metadata-based
inference until an authenticated installation confirms it.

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
repository or any other Git checkout is rejected. Metadata report names are created atomically and uniquely. The default free-space guard is 15 GiB;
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
- Seventeen synthetic CLI/PTY guard tests: passed; no proprietary inputs used.
  This includes redirected stderr, child symlinks, launcher links, disk thresholds,
  invalid minimum values, sealed originals, other Git checkout paths, and a fake
  client that must never run on guard failure.
- Authentication, owned-entitlement inspection, actual content download, content
  validation and Steam game runtime compatibility: **not executed**.
