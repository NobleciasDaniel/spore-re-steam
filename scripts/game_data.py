#!/usr/bin/env python3
"""Inventory and stage legally obtained game files without modifying originals.

Only installation manifests are read, never Steam authentication/config files.
Reports are private and use relative names. Edition identity is based on bytes,
not a directory name, storefront claim, or an ownership assertion.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

REPO = Path(__file__).resolve().parents[1]
PROFILES = json.loads((REPO / "config/editions.json").read_text())["profiles"]
OBSERVED = json.loads((REPO / "config/editions.json").read_text()).get("observed_images", [])
APP_IDS = ("17390", "17440", "24720")
FOLDERS = ("Data", "DataEP1", "SporebinEP1", "bp1content")
REQUIRED_ASSETS = ("Data/Spore_Game.package", "Data/Spore_Graphics.package",
                   "Data/Spore_Content.package", "DataEP1/Spore_EP1_Data.package")


def private_path(path):
    path = Path(path).expanduser().resolve()
    if path == REPO or REPO in path.parents:
        raise ValueError("Private inputs and outputs must be outside the source repository")
    for ancestor in (path, *path.parents):
        if (ancestor / ".git").exists():
            raise ValueError("Private inputs and outputs must be outside every Git repository")
    return path


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def pe_info(path):
    """Read bounded PE headers; do not load or execute the image."""
    with path.open("rb") as stream:
        header = stream.read(64)
        if len(header) < 64 or header[:2] != b"MZ":
            return {"format": "not-pe"}
        offset = struct.unpack_from("<I", header, 60)[0]
        if offset > path.stat().st_size - 26:
            return {"format": "invalid-pe"}
        stream.seek(offset)
        header = stream.read(26)
    if header[:4] != b"PE\0\0":
        return {"format": "invalid-pe"}
    return {"format": "pe", "machine": hex(struct.unpack_from("<H", header, 4)[0]),
            "optional_header_magic": hex(struct.unpack_from("<H", header, 24)[0])}


def vdf_parse(text):
    """Parse the quoted-key Valve text format, including escaped Windows paths."""
    tokens = re.findall(r'"((?:\\.|[^"\\])*)"|([{}])', text)
    index = 0

    def token():
        nonlocal index
        if index >= len(tokens):
            raise ValueError("Truncated installation manifest")
        value, brace = tokens[index]
        index += 1
        return brace or re.sub(r'\\([\\"])', r'\1', value)

    def obj(nested=False):
        result = {}
        while index < len(tokens):
            key = token()
            if key == "}":
                if not nested:
                    raise ValueError("Unexpected manifest closing brace")
                return result
            if key == "{":
                raise ValueError("Unexpected manifest opening brace")
            value = token()
            if value == "}":
                raise ValueError("Missing manifest value")
            result[key] = obj(True) if value == "{" else value
        if nested:
            raise ValueError("Unclosed manifest object")
        return result
    return obj()


def manifest_info(path):
    raw = vdf_parse(path.read_text(encoding="utf-8"))["AppState"]
    if not isinstance(raw, dict) or raw.get("appid") not in APP_IDS:
        return None
    # Whitelist fields: manifests can contain the owner's Steam identifier.
    return {key: raw[key] for key in ("appid", "name", "buildid", "installdir",
                                      "InstalledDepots", "StateFlags") if key in raw}


def discover(libraries):
    roots = set()
    for library in libraries:
        library = private_path(library)
        steamapps = library if library.name == "steamapps" else library / "steamapps"
        roots.add(steamapps)
        folders = steamapps / "libraryfolders.vdf"
        if folders.is_file():
            parsed = vdf_parse(folders.read_text()).get("libraryfolders", {})
            for value in parsed.values():
                if isinstance(value, dict) and isinstance(value.get("path"), str):
                    roots.add(private_path(value["path"]) / "steamapps")
    found = []
    for root in sorted(roots):
        for appid in APP_IDS:
            manifest = root / ("appmanifest_" + appid + ".acf")
            if manifest.is_file():
                entry = manifest_info(manifest)
                if entry:
                    folder = Path(entry.get("installdir", ""))
                    if folder.is_absolute() or len(folder.parts) != 1 or folder.name in (".", ".."):
                        raise ValueError("Unsafe installation directory in manifest")
                    entry["path"] = str(root / "common" / folder)
                    entry["ownership_verified"] = False
                    found.append(entry)
    return found


def files(root):
    """Do not follow links: avoid escaping the selected private installation."""
    seen = {}
    for directory, dirs, names in os.walk(root, followlinks=False):
        for name in sorted(dirs + names):
            item = Path(directory) / name
            relative = item.relative_to(root).as_posix()
            if name.lower() in ("config.vdf", "loginusers.vdf", "config.json") or name.lower().startswith("ssfn"):
                raise ValueError("Steam client/authentication tree is not a game installation: " + relative)
            if item.is_symlink():
                raise ValueError("Symlink in original installation: " + relative)
            folded = relative.casefold()
            if folded in seen:
                raise ValueError("Case-insensitive path collision: " + relative)
            seen[folded] = relative
        for name in sorted(names):
            item = Path(directory) / name
            if not item.is_file():
                raise ValueError("Non-regular game file: " + str(item.relative_to(root)))
            yield item


def inspect(root):
    root = private_path(root)
    if not root.is_dir():
        raise ValueError("Installation directory does not exist: " + str(root))
    inventory, executables, manifests = [], [], []
    for path in files(root):
        relative = path.relative_to(root).as_posix()
        entry = {"path": relative, "size": path.stat().st_size, "sha256": sha256(path)}
        inventory.append(entry)
        if path.name.lower() == "sporeapp.exe":
            match = next((p for p in PROFILES if p["sha256"] == entry["sha256"]), None)
            observed = next((p for p in OBSERVED if p["sha256"] == entry["sha256"]), None)
            executables.append({**entry, **pe_info(path), "profile": match["id"] if match else None,
                                "edition": match["id"] if match else observed["id"] if observed else None,
                                "version": "3.1.0.22" if match else observed["version"] if observed else None,
                                "status": match.get("status", "unverified") if match else observed["status"] if observed else "unknown"})
        if path.name in {"appmanifest_" + appid + ".acf" for appid in APP_IDS}:
            info = manifest_info(path)
            if info:
                manifests.append(info)
    return {"schema_version": 1, "files": sorted(inventory, key=lambda f: f["path"]),
            "executables": executables, "steam_manifests": manifests,
            "folders": [name for name in FOLDERS if (root / name).is_dir()],
            "ownership_verified": False,
            "runtime_compatibility": "unverified"}


def verify(root):
    root = private_path(root)
    if not root.is_dir():
        raise ValueError("Installation directory does not exist: " + str(root))
    missing = [name for name in ("Data", "DataEP1", "SporebinEP1") if not (root / name).is_dir()]
    if missing:
        raise ValueError("Missing required game folders: " + ", ".join(missing))
    validate_assets({name: root / name for name in FOLDERS})
    path = root / "SporebinEP1/SporeApp.exe"
    if not path.is_file() or path.is_symlink():
        raise ValueError("Missing regular SporebinEP1/SporeApp.exe")
    actual = sha256(path)
    profile = next((p for p in PROFILES if p["sha256"] == actual), None)
    if profile is None:
        raise ValueError("Unsupported executable SHA-256 " + actual +
                         ". Steam needs a separately validated recompilation profile; do not replace the reference hash.")
    return profile


def validate_assets(folders):
    missing = []
    for relative in REQUIRED_ASSETS:
        folder, name = relative.split("/", 1)
        path = folders[folder] / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size == 0:
            missing.append(relative)
    if missing:
        raise ValueError("Missing or empty required game assets: " + ", ".join(missing))


def write_json(path, report):
    path = private_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation keeps previous private evidence unchanged.
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")


def seal_acquisition(root, report):
    """Mark wrapper-managed originals after inventory without touching their bytes."""
    root = private_path(root)
    private = private_path(os.environ.get("SPORE_PRIVATE_ROOT", "~/Developer/spore-private"))
    managed = private / "steam/apps"
    try:
        parts = root.relative_to(private).parts
    except ValueError:
        parts = ()
    depot = (len(parts) == 5 and parts[:2] == ("steam", "depots") and parts[2] in APP_IDS
             and parts[3].isdigit() and parts[4].isdigit())
    if (root.parent == managed and root.name in APP_IDS) or depot:
        marker = root.with_name(root.name + ".inventory-sealed")
        if marker.is_symlink():
            raise ValueError("Inventory seal must not be a symlink")
        if not marker.exists():
            write_json(marker, {"schema_version": 1, "inventory": str(private_path(report)),
                                "note": "Use a new private root for future updates; preserve this original."})


def prepare(roots, destination):
    """Stage a symlink view; reject collisions before writing anything."""
    roots = [private_path(root) for root in roots]
    destination = private_path(destination)
    if destination.exists():
        raise ValueError("Destination already exists; select a new private build-input directory")
    if any(root == destination or root in destination.parents or destination in root.parents for root in roots):
        raise ValueError("Staging destination must be separate from original installations")
    selected = {}
    for root in roots:
        if not root.is_dir():
            raise ValueError("Installation directory does not exist: " + str(root))
        for folder in FOLDERS:
            source = root / folder
            if not source.is_dir():
                continue
            if source.is_symlink():
                raise ValueError("Original game folder must not be a symlink")
            # Validate descendants for symlinks and case collisions.
            for _ in files(source):
                pass
            if folder in selected and selected[folder] != source:
                raise ValueError("Ambiguous folder " + folder + "; select one source for it")
            selected[folder] = source
    for folder in ("Data", "DataEP1", "SporebinEP1"):
        if folder not in selected:
            raise ValueError("Missing required game folder: " + folder)
    validate_assets(selected)
    executable = selected["SporebinEP1"] / "SporeApp.exe"
    if not executable.is_file():
        raise ValueError("Missing SporebinEP1/SporeApp.exe")
    actual = sha256(executable)
    profile = next((p for p in PROFILES if p["sha256"] == actual), None)
    if profile is None:
        raise ValueError("Unsupported executable SHA-256 " + actual + "; inventory is allowed, preparation for this runtime is not")
    destination.mkdir(parents=True, mode=0o700)
    for folder, source in selected.items():
        (destination / folder).symlink_to(source, target_is_directory=True)
    write_json(destination / "preparation.json", {"profile": profile["id"], "sha256": actual,
               "sources": {key: str(value) for key, value in selected.items()},
               "note": "Private symlink view for building only; originals must remain unchanged."})
    return {"profile": profile["id"], "destination": str(destination), "runtime_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("inspect", "verify"):
        child = sub.add_parser(command)
        child.add_argument("root")
        if command == "inspect":
            child.add_argument("--output", required=True, help="New private JSON report outside Git")
    child = sub.add_parser("discover")
    child.add_argument("--library", action="append", help="Steam library root; repeatable")
    child = sub.add_parser("prepare")
    child.add_argument("--source", action="append", required=True)
    child.add_argument("--destination", required=True)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            report = inspect(args.root)
            write_json(args.output, report)
            seal_acquisition(args.root, args.output)
            result = {"report": str(private_path(args.output)), "file_count": len(report["files"]),
                      "executables": report["executables"], "runtime_compatibility": "unverified"}
        elif args.command == "verify":
            result = {"profile": verify(args.root)["id"], "runtime_verified": False}
        elif args.command == "prepare":
            result = prepare(args.source, args.destination)
        else:
            defaults = [Path.home() / "Library/Application Support/Steam"] if sys.platform == "darwin" else [Path.home() / ".local/share/Steam"]
            result = discover(args.library or defaults)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print("game-data: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
