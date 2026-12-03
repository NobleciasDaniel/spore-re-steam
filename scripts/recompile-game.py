#!/usr/bin/env python3
"""Generate private game C with the guarded profile, or check its provenance before building.

Set SPORERE_EXE and SPORERE_FUNCTIONS_CSV to private inputs. Optional
SPORERE_EXTRA_FUNCTIONS adds existing manually reviewed entries without modifying them.
This workflow does not validate Steam compatibility or complete instruction coverage.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "tools/recomp/game.py"
RECOMP = REPO / "third_party/x86recomp/tools/recomp.py"
SUPPLEMENT = REPO / "third_party/x86recomp/tools/data_entries.py"
PROVENANCE = "provenance.json"


def private_path(value):
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError("Use an absolute private path")
    path = path.resolve()
    for ancestor in (path, *path.parents):
        if ancestor == REPO or (ancestor / ".git").exists():
            raise ValueError("Game inputs and generated output must be outside every Git repository")
    return path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def file_record(path):
    if not path.is_file():
        raise ValueError("Missing input: " + str(path))
    return {"path": str(path), "size": path.stat().st_size, "sha256": digest(path)}


def validate_csv(path):
    """Validate the literal split(',') format consumed by upstream, including column four."""
    addresses = set()
    with path.open(encoding="utf-8") as stream:
        if len(stream.readline().rstrip("\r\n").split(",")) < 4:
            raise ValueError("Function CSV needs four columns: address,size,thunk,name")
        for number, line in enumerate(stream, 2):
            fields = line.rstrip("\r\n").split(",")
            if len(fields) < 4 or fields[2] not in ("true", "false"):
                raise ValueError("Invalid literal thunk flag or missing fourth CSV column at line " + str(number))
            try:
                address, size = int(fields[0], 16), int(fields[1])
            except ValueError as error:
                raise ValueError("Invalid address/size at CSV line " + str(number)) from error
            if not (0 < address <= 0xffffffff and 0 < size <= 0x100000000 - address):
                raise ValueError("Invalid PE32 function extent at CSV line " + str(number))
            if address in addresses:
                raise ValueError("Duplicate function address at CSV line " + str(number))
            addresses.add(address)
    if not addresses:
        raise ValueError("Empty function CSV; analyze the game before export")
    return len(addresses)


def extra_entries(path):
    result = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        address = int(line, 16)
        if not 0 < address <= 0xffffffff:
            raise ValueError("Invalid PE32 supplementary entry")
        result.add(address)
    return result


def source_paths():
    paths = [CONFIG, Path(__file__).resolve(), REPO / "requirements-build.txt"]
    paths += sorted((REPO / "third_party/x86recomp/tools").glob("*.py"))
    paths += sorted((REPO / "third_party/x86recomp/runtime").glob("*.h"))
    return paths


def input_state():
    # This executes the default hash guard. There is deliberately no --config override.
    config = runpy.run_path(str(CONFIG))
    image = private_path(config["IMAGE"])
    csv = private_path(config["FUNCTIONS_CSV"])
    count = validate_csv(csv)
    extra = Path(config["EXTRA_FUNCTIONS"]).expanduser()
    extra_record = None
    if os.environ.get("SPORERE_EXTRA_FUNCTIONS") or extra.exists():
        extra = private_path(extra)
        extra_entries(extra)
        extra_record = file_record(extra)
    return {"image": file_record(image), "functions_csv": file_record(csv),
            "function_count": count, "user_extra_functions": extra_record,
            "sources": {str(p.relative_to(REPO)): file_record(p)["sha256"] for p in source_paths()}}


def output_state(directory):
    paths = sorted(directory.iterdir())
    if any(p.is_symlink() or not p.is_file() for p in paths):
        raise ValueError("Generated output must contain only regular files")
    table = directory / "table.c"
    parts = list(directory.glob("part_*.c"))
    if not table.is_file() or not parts or any(p.stat().st_size == 0 for p in parts):
        raise ValueError("Missing or empty generated table/parts")
    text = table.read_text(encoding="utf-8")
    body = re.search(r"g_recomp_table\[\]\s*=\s*\{(.*?)\};", text, re.S)
    if not body or not re.search(r"\{0x[0-9a-fA-F]+u,\s*f_[0-9a-fA-F]+\}", body.group(1)):
        raise ValueError("Empty or invalid generated function table")
    extra_entries(directory / "extra_functions.txt")
    return {p.name: {"size": p.stat().st_size, "sha256": digest(p)}
            for p in paths if p.name != PROVENANCE}


def check(output):
    output = private_path(output)
    manifest = output / PROVENANCE
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Missing managed provenance; run scripts/recompile-game.py --output NEW_PRIVATE_PATH")
    record = json.loads(manifest.read_text(encoding="utf-8"))
    if record.get("schema_version") != 1:
        raise ValueError("Unsupported provenance schema")
    if record.get("inputs") != input_state():
        raise ValueError("Stale generated code: executable, metadata or generator sources changed")
    if record.get("outputs") != output_state(output):
        raise ValueError("Stale generated code: outputs were added, removed or modified")
    return {"output": str(output), "provenance": "verified", "runtime_verified": False}


def generate(output):
    output = private_path(output)
    if output.exists():
        raise ValueError("Output already exists; use --check or choose a new private directory")
    before = input_state()
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".recompile-", dir=output.parent))
    try:
        env = os.environ.copy()
        env.update(RECOMP_CONFIG=str(CONFIG), RECOMP_ROOT=str(REPO),
                   SPORERE_EXE=before["image"]["path"],
                   SPORERE_FUNCTIONS_CSV=before["functions_csv"]["path"],
                   SPORERE_EXTRA_FUNCTIONS=str(temporary / "generated_extra_functions.txt"))
        # Keep diagnostics private, including disassembly addresses and executable paths.
        with (temporary / "data_entries.log").open("w", encoding="utf-8") as log:
            subprocess.run([sys.executable, "-I", str(SUPPLEMENT)], cwd=REPO, env=env,
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        entries = extra_entries(temporary / "generated_extra_functions.txt")
        if before["user_extra_functions"]:
            entries.update(extra_entries(Path(before["user_extra_functions"]["path"])))
        merged = temporary / "extra_functions.txt"
        merged.write_text("# Generated entries plus preserved user-supplied entries\n" +
                          "".join(f"{address:08x}\n" for address in sorted(entries)), encoding="utf-8")
        env["SPORERE_EXTRA_FUNCTIONS"] = str(merged)
        with (temporary / "recompile.log").open("w", encoding="utf-8") as log:
            subprocess.run([sys.executable, "-I", str(RECOMP), "--config", str(CONFIG),
                            "--functions", "all", "--split", "400", "--out", str(temporary)],
                           cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        after = input_state()
        if before != after:
            raise ValueError("Inputs changed during generation; output was not published")
        record = {"schema_version": 1, "inputs": before, "outputs": output_state(temporary),
                  "command": ["--functions", "all", "--split", "400"],
                  "runtime_verified": False,
                  "note": "Provenance validates identity, not function coverage or gameplay."}
        (temporary / PROVENANCE).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        # Reserve the final name without overwriting even an empty directory created concurrently.
        output.mkdir(mode=0o700)
        for path in sorted(temporary.iterdir(), key=lambda p: p.name == PROVENANCE):
            # Publish provenance last; an interrupted publication cannot pass --check.
            path.rename(output / path.name)
        return {"output": str(output), "generated": True, "runtime_verified": False}
    except subprocess.CalledProcessError as error:
        # Preserve failed diagnostics privately for investigation and identify their location.
        failed = temporary.with_name(temporary.name + "-failed")
        temporary.rename(failed)
        raise ValueError("Recompiler command failed; private diagnostics: " + str(failed)) from error
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="Absolute private generated-code directory")
    parser.add_argument("--check", action="store_true", help="Reject stale or incomplete generated code")
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.output) if args.check else generate(args.output), indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print("recompile-game: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
