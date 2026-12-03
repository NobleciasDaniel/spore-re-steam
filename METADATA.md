# Private function metadata

Upstream requires a Ghidra function export but does not publish its original CSV or exporter. `tools/ghidra/ExportFunctions.java` is a replacement exporter based on the actual consumer in `third_party/x86recomp/tools/recomp.py`. It does not bypass protection, discover hidden code by itself, or guarantee equivalent upstream analysis.

## Inputs and schema

Use an owned, legitimately acquired, directly analyzable x86 PE32 executable. Keep its original image base and record its SHA-256, file version, Ghidra version, analysis options and manual corrections privately. Stop if obtaining analyzable code would require bypassing DRM. Do not mix metadata from different executables.

The CSV is `address,size,thunk,name`: address is the original virtual address in hexadecimal, size is the decimal number of addresses in Ghidra's function body, thunk is lowercase `true` or `false`, and name is informational. The fourth column matters: upstream compares column three with `false` without stripping its newline, so a three-column file would classify ordinary functions as thunks. Names have commas/newlines replaced with underscores. External functions are omitted; imports are handled by the host.

The script writes only a **new absolute path outside any Git worktree**; its parent must exist. It resolves parent symlinks, rejects a `.git` ancestor (directory or worktree file), preserves existing outputs, and publishes completed output only after iteration succeeds. Generated metadata remains private even though addresses themselves may be useful for analysis. A path can still be synchronized by an unrelated cloud application; choose private local storage.

## Ghidra workflow

Install a supported Ghidra release and its required JDK using the [official Ghidra distribution instructions](https://github.com/NationalSecurityAgency/ghidra). Keep the application, project databases, export files and logs outside the repository. The development Mac has an Android Studio bundled JDK, but its compatibility with the selected Ghidra release must be checked; no Ghidra installation or full analysis is claimed here.

Example with an explicitly selected executable and Ghidra installation:

```sh
PRIVATE="$HOME/Developer/spore-private"
REPO="$HOME/Developer/spore-re-steam"
mkdir -p "$PRIVATE/build-inputs/analysis" "$PRIVATE/reports"
# Set GHIDRA_HOME and SPORERE_EXE to verified local paths first.
"$GHIDRA_HOME/support/analyzeHeadless" \
  "$PRIVATE/build-inputs/analysis" spore-analysis \
  -import "$SPORERE_EXE" \
  -scriptPath "$REPO/tools/ghidra" \
  -postScript ExportFunctions.java "$PRIVATE/build-inputs/functions.csv" \
  -log "$PRIVATE/reports/ghidra-analysis.log" \
  -scriptlog "$PRIVATE/reports/ghidra-export.log"
```

Choose a new project/export name for another executable. Do not use `-overwrite` on an existing analysis. Alternatively open the executable in Ghidra's CodeBrowser, finish auto-analysis, add `tools/ghidra` to Script Manager's script directories and invoke the script with its absolute output argument. Refer to the installed release's headless manual for argument handling.

The exporter uses Ghidra's documented [GhidraScript](https://ghidra.re/ghidra_docs/api/ghidra/app/script/GhidraScript.html) and [Function](https://ghidra.re/ghidra_docs/api/ghidra/program/model/listing/Function.html) APIs. It exports existing analysis results without modifying the binary.

## Connecting to recompilation

The managed default-profile workflow is:

```sh
export SPORERE_EXE=/absolute/private/SporebinEP1/SporeApp.exe
export SPORERE_FUNCTIONS_CSV=/absolute/private/functions.csv
.venv/bin/python scripts/recompile-game.py --output /absolute/private/recomp/all
.venv/bin/python scripts/recompile-game.py --output /absolute/private/recomp/all --check
```

It verifies the default image hash and four-column CSV, generates supplementary
entries privately, merges optional `SPORERE_EXTRA_FUNCTIONS` without modifying
the original, and records exact source/input/output hashes in `provenance.json`.
Existing outputs are never overwritten. Use a new output directory after changing
inputs or generator sources. `scripts/build-native.sh` requires a matching
provenance check before compilation. This checks identity, not analysis coverage
or gameplay. Generation failures keep private logs for diagnosis.

Keep the output outside `re/`. Select a configuration that explicitly points `FUNCTIONS_CSV` and `EXTRA_FUNCTIONS` to private files, together with the exact matching image. Upstream supports `RECOMP_CONFIG` and `--config`; supplementary-entry generation reads `RECOMP_CONFIG`. The fork's guarded default configuration must continue rejecting unverified executable hashes.

For an independently validated private profile, the upstream tools have this form:

```sh
# PRIVATE_CONFIG must already identify a validated executable/profile and private paths.
# Do not use an alternate profile merely to evade the supported-edition guard.
RECOMP_CONFIG="$PRIVATE_CONFIG" python3 -I third_party/x86recomp/tools/data_entries.py
python3 -I third_party/x86recomp/tools/recomp.py --config "$PRIVATE_CONFIG" \
  --functions all --split 400 --out "$HOME/Developer/spore-private/build-inputs/recomp/all"
```

Do not enter guessed Steam helper addresses into a profile. `find_helpers.py` can assist comparison when both reference and target images are legitimately available, but only finds a subset of configuration values. The game's mode global and structure layout also need review.

## Validation status and acceptance

Executed on the development Mac: Java compilation of the exporter against synthetic API interface stubs, followed by a synthetic function export. Checks passed for four-column CSV output and non-thunk preservation, name sanitation, refusing an existing file, refusing Git/worktree and symlinked Git destinations, requiring an absolute destination, and temporary-file cleanup. The temporary harness was stored privately, not in upstream source.

Follow-up validation with official Ghidra 12.2 and private Temurin 25 on Apple
Silicon completed: the exporter compiled against real APIs, a synthetic PE32
was analyzed with the native decompiler, and the expected three functions were
exported. Negative destination/input checks also passed. See
[GHIDRA_VALIDATION.md](GHIDRA_VALIDATION.md) for exact tool hashes and commands.
The historical Steam image subsequently completed real Ghidra analysis:
57,629 exported functions, with an independent body-shape audit and private
receipt binding executable/CSV/exporter hashes. The isolated analysis workflow
translated 57,663 functions and compiled all 254 generated C units to ARM64
objects. Full function coverage, upstream-analysis equivalence, genuine Steam
runtime and gameplay remain unverified. See
[STEAM_LEGACY_ANALYSIS.md](STEAM_LEGACY_ANALYSIS.md) for scope and original INT3
trap classification. These artifacts are deliberately rejected by normal
game-build provenance checks.

Ghidra can return process exit 0 after a post-script exception. Automation must
check the expected new CSV, schema/function count and logs for `REPORT SCRIPT
ERROR`/other errors; exit status alone does not establish export success.

Before declaring the original build reproducible, record analysis options and function counts, compare available upstream metadata if the maintainer provides it, inspect supplemental candidates, regenerate C, review unsupported-instruction totals, compile, and exercise every required gameplay stage. A populated CSV alone does not meet that criterion.
