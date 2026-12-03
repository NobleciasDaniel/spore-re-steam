# Steam compatibility status

**Steam gameplay is not implemented or verified yet.** This fork supplies tested
macOS build portability, official content acquisition, private inventories,
strict executable identification and Spanish frontend text. Those improvements
do not make a different executable compatible with the GOG runtime.

## Evidence

The baseline is upstream `f37ac9c70cf7eddc52e7fe9cab23b6709e2d0c5a`.
Its only configured image is GOG Collection 3.1.0.22, SHA-256
`dc04aee5a3debc3f1ad4c1a937460e99a29b9bd3bc285008be83615dd5e59a37`.
The hash matches `re/target.sha256`. The reference executable is not distributed.

The owner provided official SteamCMD output confirming active entitlements for
17390, 17440 and 24720. Personal purchase/account fields are intentionally not
recorded. Official anonymous depot metadata and the acquisition mechanism were
independently queried; see [STEAM_ACQUISITION.md](STEAM_ACQUISITION.md).
The authorized app 24720 download completed with Steam state 4 and build
16096027. Its 1,459-file inventory totals 6,151,061,962 bytes including the
installation manifest. The base image is 1.3.0.29 and GA is 3.1.0.29. Both are
now identified by exact hash as observed, unsupported images; see
[STEAM_FINDINGS.md](STEAM_FINDINGS.md) for structural evidence and alternatives.

Follow-up: the historical Steam GA `3.1.0.22` executable was acquired separately
through Valve's official client, inventoried, and sealed. Its exact observed hash
is `99e5de9e5891421e518526080671844775198e0b6b125e8b71d54df821ce03c1`.
Unlike the measured 2024 image, its entry is in ordinary `.text` and it has no
`.bind` section. It remains unsupported: directly analyzable bytes are not proof
of correct translation or authentic Steam runtime integration. The Steam API
imports remain present and must retain their genuine behavior.

## Matrix

| Input/environment | Confirmed | Remaining |
| --- | --- | --- |
| Exact GOG Collection target | Existing address configuration and SHA-256 | Private executable, validated metadata, local gameplay |
| Steam base 17390 | Entitlement and base depot downloaded through GA; inventory/PE version identified | Authorized analyzable executable/runtime path; base-only image cannot substitute for GA |
| Steam Galactic Adventures 24720 | Entitlement, Windows download, full inventory and read-only PE inspection | Protected-build compatibility obstacle; distinct verified profile/runtime path |
| Steam GA historical 3.1.0.22 | Authorized partial download, exact identity, 57,663 functions translated, all 254 generated C units compiled to ARM64 objects | Exception/indirect-flow coverage and genuine Steam runtime; not a supported launch profile or playable APK |
| Steam Creepy & Cute 17440 | Active entitlement; primary17442 acquired separately, 98,031,459-byte DBPF package inventoried/sealed | Verified staging with compatible Steam runtime and in-game availability |
| macOS arm64 to Android ARM64 | Real dependency and 22 runtime-object compilation | Generated game table, final linking and playable APK |
| Linux x86_64 | Source-only synthetic tests passed on actual Ubuntu CI | Full Linux game build/runtime not executed |
| Target Android phone | Authorized ADB connection; Android17/API37, ARM64, Adreno840 and Vulkan1.4 advertised | Actual application graphics, Steam initialization, installation, gameplay and saves |

## Private inventory and preparation

`scripts/game_data.py discover` reads only installation manifests and library
locations. It does not infer ownership from manifests. With `--library`, choose
additional Steam library roots. Official SteamCMD downloads use separate app
directories under `SPORE_PRIVATE_ROOT/steam/apps` and may not appear in the
desktop client's library list.

```sh
python3 scripts/inspect-game.py "$HOME/Developer/spore-private/steam/apps/24720" \
  --output "$HOME/Developer/spore-private/reports/ga-inventory-1.json"
python3 scripts/verify-game.py "$HOME/Developer/spore-private/steam/apps/24720"
```

Inventory is allowed for unknown executables. It records relative file names,
sizes, SHA-256, bounded PE header information, exact known profiles, selected
Steam app/build/depot fields and recognized folders. Unknown game version is
reported as null, never guessed from its file name. Authentication file names
and symlinks are refused. Reports must be new private files outside any Git
checkout. A successful inventory of a wrapper-managed app writes a sibling
`APP_ID.inventory-sealed` marker; later updates must use a fresh private root.
The original game directory is not changed by inventory.

Verification requires the exact configured executable and the nonempty archives
that Android setup expects. It rejects unknown hashes with an actionable error.
Directory/file checks establish necessary inputs, not full asset validity.

For supported inputs only, prepare a private symlink view:

```sh
python3 scripts/prepare-game.py --source /private/base \
  --source /private/expansion --destination /private/build-inputs/game-1
```

The preparation tool rejects ambiguous same-name folders, symlinks in originals,
case collisions, existing destinations and nested source/destination paths. It
does not overlay or modify original files. The view is for host development;
copying assets to Android requires resolving the links into a new destination.
Known canonical folder/file casing is required by host preparation on a
case-sensitive filesystem; upstream Android setup itself resolves case variants.

## Why a Steam profile is substantive work

The recompiler hardcodes CRT helpers, import slots, setjmp/longjmp targets and
the image base. The native runtime additionally reads a GOG-specific game-mode
global and structure layout. Function boundaries and supplemental entries are
required to generate every dispatchable guest function. The original CSV and
analysis corrections are absent from upstream. See [ARCHITECTURE.md](ARCHITECTURE.md)
and [METADATA.md](METADATA.md).

After legally acquiring the Steam executable, compare its hash, PE sections,
imports and layout against available legitimate reference evidence. If directly
analyzable, generate private metadata and map each configuration/runtime hook.
If a required component enforces DRM or authentication, preserve that mechanism;
do not remove it or distribute replacements. Ownership alone does not establish
that this runtime can execute that edition. No alternate hash/profile is added
until its technical requirements can be validated.

Upstream has no explicit source license in the inspected revision. Preserve all
notices; the fork does not grant rights to upstream or game content. No release
or upstream PR has been published. Distribution terms need clarification before
shipping binaries or offering broader reuse permissions.
