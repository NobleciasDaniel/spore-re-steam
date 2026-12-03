#!/usr/bin/env python3
"""Request two reviewed depots through SteamCMD's own cached login, without prompts."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
RECIPES = {
    "legacy-dlls": ("24720", "24721", "7407510787032991484", "*.dll",
                    "steam-legacy-runtime-snapshot"),
    "creepy-cute": ("17440", "17442", "3892096300264012694", "", ""),
}


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        # Do not echo unexpected arguments: a caller might mistakenly supply a secret.
        self.exit(2, "Invalid arguments; use --help. Never supply passwords or Guard codes.\n")


def checked_path(value):
    """Check every existing ancestor without following links or reading auth files."""
    path = Path(os.path.abspath(Path(value).expanduser()))
    if any(ord(c) < 32 or c in '\\";\'' for c in str(path)):
        raise ValueError("Unsupported private path characters")
    if path == REPO or REPO in path.parents:
        raise ValueError("Private storage must be outside the source repository")
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError("Symlink in controlled path")
        git = part / ".git"
        if git.exists() or git.is_symlink():
            raise ValueError("Private storage must be outside every Git checkout")
        seal = part.with_name(part.name + ".inventory-sealed") if part.name else None
        if seal and (seal.exists() or seal.is_symlink()):
            raise ValueError("Inventoried originals are sealed; choose a new private root")
    return path


def command(client, account, recipe, destination):
    app, depot, manifest, file_filter, _ = RECIPES[recipe]
    return [str(client), "+@NoPromptForPassword", "1", "+@ShutdownOnFailedCommand", "1",
            "+@sSteamCmdForcePlatformType", "windows", "+login", account,
            "+sDepotDownloadFileFilter", file_filter,
            "+download_depot", app, depot, manifest, "0", str(destination),
            "+sDepotDownloadFileFilter", "", "+quit"]


def stop_group(process):
    """Terminate only the new session created for this invocation, including children."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        pass
    # A child can ignore TERM even when its parent exits. Kill the remaining group.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def run(recipe, account, private, client, timeout):
    if not re.fullmatch(r"[A-Za-z0-9_@.-]{1,128}", account) or account.lower() == "anonymous":
        raise ValueError("Supply only the owning account login name, never a password")
    if not 1 <= timeout <= 1800:
        raise ValueError("Timeout must be between 1 and 1800 seconds")
    private = checked_path(private)
    client = checked_path(client)
    if not client.is_file() or not os.access(client, os.X_OK):
        raise ValueError("Installed official SteamCMD launcher is missing or not executable")
    app, depot, manifest, file_filter, prefix = RECIPES[recipe]
    destination = checked_path(private / prefix / "steam/depots" / app / depot / manifest)
    receipt = checked_path(destination.with_name(manifest + ".acquisition-result.json"))
    if destination.exists() or receipt.exists():
        raise ValueError("Destination or receipt already exists; use a new private root")
    existing = private
    while not existing.exists():
        existing = existing.parent
    if shutil.disk_usage(existing).free < 1024 ** 3:
        raise ValueError("At least 1 GiB free space is required for these scoped recipes")
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Recheck after creation, then reserve both new paths exclusively.
    checked_path(destination)
    checked_path(receipt)
    descriptor = os.open(receipt, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    report = {"schema": "sporere-cached-acquisition-v1", "recipe": recipe,
              "app_id": app, "depot_id": depot, "manifest_id": manifest,
              "requested_filter": file_filter, "exit_code": None, "timed_out": False,
              "client_completed": False, "completion_verified": False,
              "inventory_required": True, "runtime_verified": False}
    started = time.monotonic()
    with os.fdopen(descriptor, "w") as output:
        # Preserve a useful incomplete receipt if the wrapper is interrupted abruptly.
        json.dump(report, output, indent=2)
        output.flush()
        try:
            destination.mkdir(mode=0o700)
            process = subprocess.Popen(command(client, account, recipe, destination),
                                       cwd=private, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       start_new_session=True)
            try:
                report["exit_code"] = process.wait(timeout=timeout)
                report["client_completed"] = report["exit_code"] == 0
                stop_group(process)
            except subprocess.TimeoutExpired:
                report["timed_out"] = True
                stop_group(process)
                report["exit_code"] = process.returncode
            except BaseException:
                stop_group(process)
                raise
        finally:
            report["elapsed_seconds"] = round(time.monotonic() - started, 3)
            output.seek(0)
            output.truncate()
            json.dump(report, output, indent=2)
            output.write("\n")
    # No success claim about transferred files; inspect-game.py must inventory them.
    print("Client finished; inspect the private depot and acquisition receipt." if
          report["client_completed"] else
          "Client did not complete. Use the owner's official Terminal session if authentication is needed.")
    return 0 if report["client_completed"] else 1


def main():
    parser = QuietParser(description=__doc__)
    parser.add_argument("recipe", choices=RECIPES)
    parser.add_argument("--account", required=True, help="Owning login name only; no password or Guard code")
    parser.add_argument("--timeout", type=int, default=120, help="Bounded runtime in seconds (1–1800)")
    args = parser.parse_args()
    private = Path(os.environ.get("SPORE_PRIVATE_ROOT", "~/Developer/spore-private")).expanduser()
    client = os.environ.get("STEAMCMD", str(private / "downloads/steamcmd-macos/steamcmd.sh"))
    os.umask(0o077)
    try:
        return run(args.recipe, args.account, private, client, args.timeout)
    except (OSError, ValueError):
        # Never print subprocess argv or exception details containing account input.
        print("Acquisition refused: check private paths, seals, space, client and arguments; use a new snapshot.",
              file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Acquisition interrupted; its process group was stopped.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
