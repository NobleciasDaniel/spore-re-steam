#!/usr/bin/env python3
"""Generate nonrunnable private C for one historical Steam image; never link or launch it.

Requires a completed Ghidra receipt binding the exact executable, CSV and exporter.
This is an analysis experiment, not the supported game build workflow.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "tools/recomp/steam_legacy_analysis.py"
RECOMP = REPO / "third_party/x86recomp/tools/recomp.py"
EXPECTED_SHA256 = "99e5de9e5891421e518526080671844775198e0b6b125e8b71d54df821ce03c1"
SCHEMA = "sporere-steam-static-analysis-v1"
PROVENANCE = "analysis-provenance.json"
FLAGS = ["--functions", "all", "--split", "400", "--no-native", "--no-fold-rodata"]
spec = importlib.util.spec_from_file_location("managed_recompile", REPO / "scripts/recompile-game.py")
managed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(managed)


def private_path(value):
    path = managed.private_path(value)
    if any((parent / ".git").is_symlink() for parent in (path, *path.parents)):
        raise ValueError("Analysis inputs/output must be outside every Git repository")
    return path


def output_path(value):
    path = private_path(value)
    for ancestor in (path, *path.parents):
        if not ancestor.name:
            continue
        seal = ancestor.with_name(ancestor.name + ".inventory-sealed")
        if seal.exists() or seal.is_symlink():
            raise ValueError("Analysis output must not modify an inventoried and sealed snapshot")
    return path


def inputs(image, csv, receipt):
    if os.environ.get("RECOMP_CONFIG") or os.environ.get("SPORERE_EXTRA_FUNCTIONS"):
        raise ValueError("Analysis does not accept profile or supplementary-entry overrides")
    image, csv, receipt = map(private_path, (image, csv, receipt))
    image_record, csv_record, receipt_record = map(managed.file_record, (image, csv, receipt))
    if image_record["sha256"] != EXPECTED_SHA256:
        raise ValueError("Wrong executable: historical Steam GA SHA-256 required")
    count = managed.validate_csv(csv)
    evidence = json.loads(receipt.read_text(encoding="utf-8"))
    if not isinstance(evidence, dict) or evidence.get("schema") != "sporere-ghidra-analysis-v1":
        raise ValueError("Unsupported Ghidra metadata receipt schema")
    if (evidence.get("image_sha256") != image_record["sha256"] or
            evidence.get("functions_csv_sha256") != csv_record["sha256"]):
        raise ValueError("Metadata receipt does not match executable/CSV identity")
    exporter = REPO / "tools/ghidra/ExportFunctions.java"
    if evidence.get("exporter_sha256") != managed.digest(exporter):
        raise ValueError("Metadata receipt exporter hash does not match the reviewed exporter")
    if (evidence.get("analysis_completed") is not True or
            evidence.get("body_extent_audit_completed") is not True or
            not isinstance(evidence.get("ghidra_version"), str) or not evidence["ghidra_version"].strip()):
        raise ValueError("Metadata receipt requires completed Ghidra analysis and body-extent audit")
    paths = set(managed.source_paths()) | {CONFIG, Path(__file__).resolve(), exporter}
    return {"image": image_record, "functions_csv": csv_record, "metadata_receipt": receipt_record,
            "function_count": count,
            "sources": {str(p.relative_to(REPO)): managed.digest(p) for p in sorted(paths)}}


def outputs(directory):
    if (directory / "provenance.json").exists() or (directory / "provenance.json").is_symlink():
        raise ValueError("Analysis output must not contain supported-build provenance")
    state = managed.output_state(directory)
    state.pop(PROVENANCE, None)
    if "NONRUNNABLE.txt" not in state:
        raise ValueError("Missing analysis-only artifact marker")
    return state


def check(output, image, csv, receipt):
    output = output_path(output)
    record_path = output / PROVENANCE
    if record_path.is_symlink():
        raise ValueError("Analysis provenance must not be a symlink")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if record.get("schema") != SCHEMA or record.get("runnable") is not False:
        raise ValueError("Unsupported analysis provenance")
    if (record.get("flags") != FLAGS or record.get("supplementary_entries") != "none" or
            record.get("coverage_verified") is not False or record.get("authentication_verified") is not False):
        raise ValueError("Analysis provenance does not preserve the analysis-only contract")
    if record.get("inputs") != inputs(image, csv, receipt) or record.get("outputs") != outputs(output):
        raise ValueError("Stale analysis inputs or generated output")
    return {"output": str(output), "analysis_provenance": "verified", "runnable": False}


def generate(output, image, csv, receipt):
    output = output_path(output)
    if output.exists():
        raise ValueError("Output already exists; choose a new private directory or use --check")
    before = inputs(image, csv, receipt)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".steam-analysis-", dir=output.parent))
    try:
        extra = temporary / "extra_functions.txt"
        extra.write_text("# No supplemental entries: initial metadata-only analysis experiment.\n")
        (temporary / "NONRUNNABLE.txt").write_text(
            "ANALYSIS ONLY. Not a supported game build. Do not link the GOG host, package or launch.\n"
            "Metadata coverage and instruction semantics remain provisional; no data_entries supplementation.\n")
        env = os.environ.copy()
        env.update(RECOMP_CONFIG=str(CONFIG), RECOMP_ROOT=str(REPO),
                   SPORERE_ANALYSIS_EXE=before["image"]["path"],
                   SPORERE_ANALYSIS_CSV=before["functions_csv"]["path"], SPORERE_ANALYSIS_EXTRA=str(extra))
        command = [sys.executable, "-I", str(RECOMP), "--config", str(CONFIG), *FLAGS, "--out", str(temporary)]
        with (temporary / "recompile.log").open("w") as log:
            subprocess.run(command, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        if before != inputs(image, csv, receipt):
            raise ValueError("Inputs changed during analysis; output not published")
        record = {"schema": SCHEMA, "runnable": False, "inputs": before, "outputs": outputs(temporary),
                  "flags": FLAGS, "supplementary_entries": "none", "coverage_verified": False,
                  "authentication_verified": False,
                  "note": "Compiler success can include runtime traps; inspect the private generated code and log."}
        (temporary / PROVENANCE).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        output.mkdir(mode=0o700)
        for path in sorted(temporary.iterdir(), key=lambda p: p.name == PROVENANCE):
            path.rename(output / path.name)
        return {"output": str(output), "generated": True, "runnable": False}
    except subprocess.CalledProcessError as error:
        failed = temporary.with_name(temporary.name + "-failed")
        temporary.rename(failed)
        raise ValueError("Static analysis failed; private diagnostics: " + str(failed)) from error
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, help="Absolute private historical Steam executable")
    parser.add_argument("--functions-csv", required=True, help="Absolute private Ghidra export")
    parser.add_argument("--metadata-receipt", required=True, help="Private completed Ghidra validation receipt")
    parser.add_argument("--output", required=True, help="New absolute private output directory")
    parser.add_argument("--check", action="store_true", help="Verify analysis provenance, never runtime support")
    args = parser.parse_args()
    try:
        action = check if args.check else generate
        print(json.dumps(action(args.output, args.exe, args.functions_csv, args.metadata_receipt), indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        print("analyze-steam-legacy: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
