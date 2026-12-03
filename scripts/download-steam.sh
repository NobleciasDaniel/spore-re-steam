#!/usr/bin/env bash
# Use Valve's client and interactive authentication; never handle passwords here.
set -euo pipefail
umask 077
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PRIVATE=${SPORE_PRIVATE_ROOT:-"$HOME/Developer/spore-private"}
usage() {
    cat <<'HELP'
Usage: scripts/download-steam.sh [--help | --bootstrap | --metadata | --session | --download APP_ID | --download-depot 17440 17442 | --download-ga-legacy]

--bootstrap       Install the official macOS SteamCMD bootstrap outside the repository.
--metadata        Query public app/depot metadata anonymously; no game download.
--session         Open SteamCMD for interactive login and entitlement inspection.
--download ID     Download/update one selected, owned app using official password prompts.
                  Allowed IDs: 17390, 17440, 24720. Verify entitlements in --session first.
--download-depot APP DEPOT
                  Fetch only the verified C&C pair 17440/17442, pinned public manifest.
                  Refresh --metadata first; no arbitrary app/depot/manifest is accepted.
--download-ga-legacy
                  Request only *.exe from the pinned historical GA candidate, separately.
                  Availability, protection and runtime compatibility remain unverified.

Environment: SPORE_PRIVATE_ROOT (default ~/Developer/spore-private), STEAMCMD
(path to an installed official client), SPORE_STEAM_MIN_FREE_GIB (default 15 for
full apps, 1 for the 98 MB C&C depot, at least 4 for the historical GA candidate).
Passwords and Steam Guard codes must ONLY be entered at the official client prompt.
Do not run authenticated modes through logging, screen recording, tee, or an agent PTY.
HELP
}
fail() { printf 'Error: %s\n' "$*" >&2; exit 1; }
mode=${1:---help}
case "$mode" in
    --help|-h) usage; exit 0 ;;
    --bootstrap|--metadata|--session) [ "$#" -eq 1 ] || { usage >&2; exit 2; } ;;
    --download) [ "$#" -eq 2 ] || { usage >&2; exit 2; }
        case "$2" in 17390|17440|24720) app=$2 ;; *) fail 'Unsupported app ID.' ;; esac ;;
    --download-depot) [ "$#" -eq 3 ] || { usage >&2; exit 2; }
        [ "$2/$3" = 17440/17442 ] || fail 'Unsupported app/depot pair; only 17440/17442 is verified.'
        app=17440
        depot=17442
        # Confirmed by Valve's public app_info_print 17440 on 2026-12-03.
        manifest=3892096300264012694
        ;;
    --download-ga-legacy) [ "$#" -eq 1 ] || { usage >&2; exit 2; }
        app=24720
        depot=24721
        # Maintainer-published candidate, not an assertion of Valve availability or compatibility:
        # https://launcherkit.sporecommunity.com/support/game-versions
        manifest=7407510787032991484
        ;;
    *) usage >&2; exit 2 ;;
esac
# Resolve before creation so a symlink cannot place private data inside the checkout.
PRIVATE=$(python3 - "$PRIVATE" "$ROOT" <<'PY'
from pathlib import Path
import sys
p, repo = (Path(s).expanduser().resolve() for s in sys.argv[1:])
if p == repo or repo in p.parents:
    sys.exit('Private storage must be outside the source repository.')
if any((parent / '.git').exists() or (parent / '.git').is_symlink() for parent in (p, *p.parents)):
    sys.exit('Private storage must be outside every Git checkout.')
if any(c in str(p) for c in ('\n', '\r', '"')):
    sys.exit('Private storage path contains unsupported characters.')
print(p)
PY
)
# Reject symlinks in destinations we control, including existing files. This
# prevents child links from redirecting writes after the private root was checked.
check_destinations() {
    python3 - "$PRIVATE" "$@" <<'PYPATH'
from pathlib import Path
import sys
root = Path(sys.argv[1])
for value in sys.argv[2:]:
    target = Path(value)
    if target != root and root not in target.parents:
        sys.exit('Destination must be inside private storage.')
    for part in (target, *target.parents):
        if part == root:
            break
        if part.is_symlink():
            sys.exit(f'Symlink in private write destination: {part}')
        if (part / '.git').exists() or (part / '.git').is_symlink():
            sys.exit(f'Private write destination is inside a Git checkout: {part}')
PYPATH
}
# tar and Steam may write nested paths. Reject pre-existing links in the subtree
# they will modify. Do not read files or inspect authentication contents.
check_tree_links() {
    python3 - "$1" <<'PYTREE'
import os, pathlib, sys
for parent, dirs, files in os.walk(sys.argv[1], followlinks=False):
    for name in dirs + files:
        path = pathlib.Path(parent, name)
        if path.is_symlink():
            sys.exit(f'Symlink in mutable destination tree: {path}')
        if name == '.git':
            sys.exit(f'Git checkout in mutable destination tree: {path}')
PYTREE
}
CLIENT=${STEAMCMD:-"$PRIVATE/downloads/steamcmd-macos/steamcmd.sh"}
CLIENT=$(python3 - "$CLIENT" "$ROOT" <<'PYCLIENT'
from pathlib import Path
import sys
client, repo = (Path(value).expanduser().resolve() for value in sys.argv[1:])
if client == repo or repo in client.parents:
    sys.exit('SteamCMD must be outside the source repository.')
if any((parent / '.git').exists() or (parent / '.git').is_symlink() for parent in client.parents):
    sys.exit('SteamCMD must be outside every Git checkout.')
print(client)
PYCLIENT
)
check_destinations "$PRIVATE/downloads" "$PRIVATE/reports" "$PRIVATE/steam/apps"
mkdir -p "$PRIVATE/downloads" "$PRIVATE/reports" "$PRIVATE/steam/apps"
if [ "$mode" = --bootstrap ]; then
    [ "$(uname -s)" = Darwin ] || fail 'Use your distribution SteamCMD package on Linux, then set STEAMCMD.'
    destination="$PRIVATE/downloads/steamcmd-macos"
    check_destinations "$destination" "$destination/steamcmd.sh" \
        "$PRIVATE/downloads/steamcmd_osx.tar.gz" "$PRIVATE/downloads/steamcmd_osx.tar.gz.part"
    check_tree_links "$destination"
    if [ -x "$destination/steamcmd.sh" ]; then
        printf 'SteamCMD is already installed at %s\n' "$destination"
        exit 0
    fi
    archive="$PRIVATE/downloads/steamcmd_osx.tar.gz"
    # Pin the official bootstrap; the Valve client then self-updates normally.
    expected=8ecc17c8988e5acadcc78e631c48490f76150f2dfaa6cf8d7b4b67b097bd753b
    curl --fail --location --proto '=https' --tlsv1.2 --retry 3 \
        --output "$archive.part" https://steamcdn-a.akamaihd.net/client/installer/steamcmd_osx.tar.gz
    actual=$(shasum -a 256 "$archive.part" | awk '{print $1}')
    [ "$actual" = "$expected" ] || fail 'Valve bootstrap changed; review the official download and update the pinned hash.'
    mv "$archive.part" "$archive"
    mkdir -p "$destination"
    tar -xzf "$archive" -C "$destination"
    printf 'Installed official x86_64 SteamCMD. Apple Silicon requires Rosetta.\n'
    (cd "$PRIVATE" && "$destination/steamcmd.sh" +quit)
    exit 0
fi
[ -x "$CLIENT" ] || fail 'SteamCMD missing. Run --bootstrap on macOS, or set STEAMCMD to the official client.'
cd "$PRIVATE"
if [ "$mode" = --metadata ]; then
    stamp=$(date -u +%Y%m%dT%H%M%SZ)
    report=$(python3 - "$PRIVATE/reports" "$stamp" <<'PYREPORT'
import os, sys, tempfile
fd, path = tempfile.mkstemp(prefix=f'steam-public-appinfo-{sys.argv[2]}-', suffix='.txt', dir=sys.argv[1])
os.close(fd)
print(path)
PYREPORT
)
    # Anonymous metadata only: do not capture an authenticated session.
    "$CLIENT" +@sSteamCmdForcePlatformType windows +login anonymous +app_info_update 1 \
        +app_info_print 17390 +app_info_print 17440 +app_info_print 24720 +quit \
        > "$report"
    python3 - "$report" <<'PYINFO'
import pathlib, sys
text = pathlib.Path(sys.argv[1]).read_text(errors='replace')
for app in ('17390', '17440', '24720'):
    if f'AppID : {app},' not in text:
        sys.exit(f'Incomplete public metadata for app {app}; inspect the private report and retry.')
PYINFO
    printf 'Public metadata saved to %s\n' "$report"
    exit 0
fi
[ -t 0 ] && [ -t 1 ] && [ -t 2 ] || fail 'Authenticated modes require your own interactive Terminal, with no output redirection.'
if [ "$mode" = --session ]; then
    cat <<'HELP'
At Steam> enter login YOUR_ACCOUNT (without a password argument).
Enter password/Steam Guard only when Valve prompts. Then inspect:
  licenses_for_app 17390
  licenses_for_app 17440
  licenses_for_app 24720
  app_info_print 24720 depots
Run quit after checking which apps your account owns. Do not paste private output into chat.
Public depot metadata is not ownership evidence. Never use app_license_request here.
HELP
    exec "$CLIENT" +@sSteamCmdForcePlatformType windows
fi
default_min_gib=15
if [ "$mode" = --download-depot ] || [ "$mode" = --download-ga-legacy ]; then
    install="$PRIVATE/steam/depots/$app/$depot/$manifest"
    default_min_gib=1
    if [ "$mode" = --download-ga-legacy ]; then default_min_gib=4; fi
else
    install="$PRIVATE/steam/apps/$app"
fi
seal="$install.inventory-sealed"
if [ -e "$seal" ] || [ -L "$seal" ]; then
    fail 'This installation was inventoried and sealed. Use a new SPORE_PRIVATE_ROOT snapshot for further downloads.'
fi
check_destinations "$install"
if [ "$mode" = --download-ga-legacy ]; then
    check_destinations "$install.download-scope.json"
fi
check_tree_links "$install"
min_gib=${SPORE_STEAM_MIN_FREE_GIB:-$default_min_gib}
case "$min_gib" in ''|*[!0-9]*) fail 'SPORE_STEAM_MIN_FREE_GIB must be a positive integer.' ;; esac
[ "$min_gib" -gt 0 ] || fail 'Minimum free space must be positive.'
if [ "$mode" = --download-ga-legacy ] && [ "$min_gib" -lt 4 ]; then
    fail 'Historical GA acquisition requires a minimum of 4 GiB; the override may only increase it.'
fi
python3 - "$PRIVATE" "$min_gib" <<'PY'
import shutil, sys
free = shutil.disk_usage(sys.argv[1]).free / (1024**3)
minimum = int(sys.argv[2])
if free < minimum:
    sys.exit(f'Only {free:.1f} GiB free; need at least {minimum} GiB for this download workflow.')
PY
mkdir -p "$install"
if [ "$mode" = --download-ga-legacy ]; then
    # Request provenance outside the depot; this is not a completion/inventory marker.
    python3 - "$install.download-scope.json" <<'PYSCOPE'
import json, os, pathlib, sys, tempfile
path = pathlib.Path(sys.argv[1])
scope = {'schema': 1, 'app_id': '24720', 'depot_id': '24721',
         'manifest_id': '7407510787032991484', 'requested_filter': '*.exe',
         'scope': 'partial-executables-only', 'completion_verified': False,
         'source': 'https://launcherkit.sporecommunity.com/support/game-versions'}
fd, temporary = tempfile.mkstemp(prefix='.download-scope-', dir=path.parent)
try:
    with os.fdopen(fd, 'w') as stream:
        json.dump(scope, stream, indent=2)
        stream.write('\n')
    try:
        os.link(temporary, path)  # Publish without overwriting an existing request record.
    except FileExistsError:
        try:
            existing_fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(existing_fd) as stream:
                existing = json.load(stream)
        except (OSError, ValueError):
            sys.exit('Existing historical download scope is unreadable; use a new private snapshot.')
        if existing != scope:
            sys.exit('Existing historical download scope differs; use a new private snapshot.')
finally:
    if os.path.exists(temporary):
        os.unlink(temporary)
PYSCOPE
fi
printf 'Selected app: %s. Destination: %s\n' "$app" "$install"
if [ "$mode" = --download-ga-legacy ]; then
    printf 'Historical candidate depot: %s. Pinned manifest: %s. Availability/protection/compatibility unverified.\n' "$depot" "$manifest"
    printf 'Partial executable-only request (*.exe); inspect actual contents before drawing conclusions.\n'
elif [ "$mode" = --download-depot ]; then
    printf 'Depot: %s. Pinned manifest: %s. Refresh --metadata before acquisition.\n' "$depot" "$manifest"
fi
printf 'Confirm ownership using --session first. Valve will enforce actual access.\n'
printf 'Steam account name (NOT your password): '
IFS= read -r account
# Steam command parsing has its own quoting rules. Account names never need these characters.
case "$account" in ''|*[!a-zA-Z0-9_@.-]*) fail 'Enter only a Steam account name; do not enter a password.' ;; esac
# No password, guard code, or session token is accepted, saved, or placed in argv.
# licenses_for_app displays official entitlement information; app_update enforces it.
if [ "$mode" = --download-depot ] || [ "$mode" = --download-ga-legacy ]; then
    # Official help specifies destination as argument five. Zero requests no delta.
    # Do not use force_install_dir: download_depot has its own destination argument.
    if [ "$mode" = --download-ga-legacy ]; then
        # Official client variable; not an arbitrary filter supplied by the caller.
        # Reset after success. On failure the client may quit before the reset runs.
        exec "$CLIENT" +@sSteamCmdForcePlatformType windows +@ShutdownOnFailedCommand 1 \
            +login "$account" +licenses_for_app 17390 +licenses_for_app "$app" \
            +sDepotDownloadFileFilter '*.exe' \
            +download_depot "$app" "$depot" "$manifest" 0 "$install" \
            +sDepotDownloadFileFilter '' +quit
    fi
    exec "$CLIENT" +@sSteamCmdForcePlatformType windows +@ShutdownOnFailedCommand 1 \
        +login "$account" +licenses_for_app 17390 +licenses_for_app "$app" \
        +sDepotDownloadFileFilter '' \
        +download_depot "$app" "$depot" "$manifest" 0 "$install" +quit
fi
exec "$CLIENT" +@sSteamCmdForcePlatformType windows +@ShutdownOnFailedCommand 1 \
    +force_install_dir "$install" +login "$account" +licenses_for_app 17390 \
    +licenses_for_app "$app" +sDepotDownloadFileFilter '' +app_update "$app" validate +quit
