# Historical Steam GA: bounded static-analysis evidence

Reviewed 2026-12-03. The official historical depot candidate is materially more
amenable to ordinary static analysis than the current Steam executable. This is
new evidence for a separate Steam analysis experiment, **not** proof of runtime
compatibility, absence of all protection, or equivalence to GOG.

## Independently measured image

The source is app `24720`, depot `24721`, manifest `7407510787032991484`, downloaded
as a separate executable-only snapshot. Read-only parsing of the original
`SporebinEP1/SporeApp.exe` confirmed:

| Property | Historical Steam image |
| --- | --- |
| SHA-256 | `99e5de9e5891421e518526080671844775198e0b6b125e8b71d54df821ce03c1` |
| File size | 24,885,248 bytes |
| File version | 3.1.0.22 |
| Architecture / preferred base | PE32 x86 / `0x00400000` |
| Entry RVA / VA | `0x00de11e1` / `0x011e11e1`, inside `.text` |
| Image size | 26,271,744 bytes |
| `.text` entropy | 6.6382116026 bits/byte |
| Section names | `.text`, `.rdata`, `.data`, `.tls`, `CONST`, `.rsrc`, `.reloc`; no `.bind` |
| Static TLS | 12 initialized bytes; no callback entries observed |

Hashing before and after inspection confirmed unchanged input. The current Steam
3.1.0.29 image instead has an entry in `.bind` and `.text` entropy near 8. The
historical file's selected code regions decode as ordinary x86 instructions.
These measurements support attempting static translation of this exact file;
they do not establish that every instruction or authentication path is understood.

## Comparison with published configuration, without GOG bytes

Only upstream configuration/source was compared. No GOG executable or original
upstream private function database was available or used. The GOG reference SHA
is different, and `re/decomp/functions.csv` is absent from the published baseline.
The existing `find_helpers.py` requires a reference executable, so its
cross-image signature matching was not used.

The following addresses from `tools/recomp/game.py` independently resolve to the
named imports in the historical Steam PE's own import table:

| Import / thunk | Confirmed Steam VA |
| --- | --- |
| `MSVCR90.dll!_setjmp3` IAT slot | `0x013cc440` |
| `MSVCR90.dll!longjmp` IAT slot | `0x013cc430` |
| Indirect jump thunk targeting the `_setjmp3` slot | `0x011e0cec` |
| `MSVCR90.dll!memset` IAT slot | `0x013cc478` |
| `MSVCR90.dll!memcpy` IAT slot | `0x013cc47c` |
| `MSVCR90.dll!memmove` IAT slot | `0x013cc480` |

Bounded private decoding at the seven configured helper addresses is consistent
with the expected operation families: `allshl` at `0x011e0720`, `chkstk` at
`0x011e0740`, `ftol2` at `0x011e0886`, `aullshr` at `0x011e0910`, `allmul` at
`0x011e0ad0`, and aligned stack-helper wrappers at `0x011e0cc0`/`0x011e0cd6`.
This is preliminary semantic identification, not full ABI/edge-case equivalence
testing. The first analysis configuration therefore enables **no helper or memory
import inlining**, despite these promising address matches.

The runtime's candidate game-mode global `0x015fd8b0` lies in zero-filled `.data`
and has two PE relocation references. That establishes addressability and
references, not its manager type or the runtime's assumed offsets (`0x28`,
`0x14`, `0x18`) and 24-byte record layout. Those assumptions remain unverified.
The preferred base and image extent fit the current reserved engine region, but
this is only an address-space observation.

## Steam requirements remain separate

The historical executable imports `SteamApps`, `SteamAPI_Shutdown`, and
`SteamAPI_Init` at IAT addresses `0x013cc7fc`, `0x013cc800`, and `0x013cc804`.
The executable-only download does not contain its companion DLLs. Both
`steam_api.dll` copies in the separately sealed current installation export those
three names; export presence does not establish historical provenance, complete
interface compatibility, or successful authentication. No DLL was copied or
substituted.

The current GOG host's constant-success Steam replacements are not a legitimate
implementation for this Steam experiment. No generated game code is linked with
that host. Actual client initialization, required DLLs, callbacks/ABI, original
failure/offline behavior, rendering, and device gameplay remain unverified.
The broader runtime/coherence considerations in
[AUTH_PRESERVING_ARCHITECTURE.md](AUTH_PRESERVING_ARCHITECTURE.md) still apply where
the original program needs them; the historical measurements do not establish
that it necessarily has the same protected-startup behavior as the current build.

## Isolated analysis workflow

`scripts/analyze-steam-legacy.py` and
`tools/recomp/steam_legacy_analysis.py` provide a separate, exact-hash experiment.
They do not enable a supported edition or modify normal build guards.

```sh
python3 scripts/analyze-steam-legacy.py \
  --exe /absolute/private/historical/SporebinEP1/SporeApp.exe \
  --functions-csv /absolute/private/ghidra/exports/functions.csv \
  --metadata-receipt /absolute/private/ghidra/validation.json \
  --output /absolute/private/analysis/generated-c
```

Use the project Python environment with its pinned recompiler dependencies.
The output must be new, outside every Git checkout and outside sealed inventory
trees. Repeat the same arguments with `--check` to verify the analysis artifact's
provenance. The required private receipt has schema
`sporere-ghidra-analysis-v1`, exact `image_sha256`, `functions_csv_sha256`, and
`exporter_sha256`, a nonempty `ghidra_version`, and true `analysis_completed` and
`body_extent_audit_completed` fields. Hashes bind reported identity; they do not
independently certify function discovery or semantic correctness.

Generation uses the verified setjmp/longjmp slots, empty `INLINE_HELPERS`, empty
`INLINE_IMPORTS`, empty `NATIVE_OVERRIDES`, `--no-native`, and `--no-fold-rodata`.
It supplies no `data_entries.py` supplementation or manually invented entries.
The upstream recompiler can still discover direct call/jump targets. Its
function-extent heuristic already accounts for Ghidra's body-count/extent
difference; the receipt's body audit does not make that heuristic complete.

All C, logs, metadata and provenance remain private. Output contains
`NONRUNNABLE.txt` and `analysis-provenance.json` with a distinct schema and false
runtime/authentication/coverage claims. The normal managed builder rejects this
directory, including if its analysis receipt is renamed to `provenance.json`.
No launch, APK packaging, runtime linking or authentication substitute occurs.
Object-only compilation is a later syntax/code-generation check, not execution.

## Validation and next gates

Nine synthetic tests cover exact-image/config rejection, mismatched or incomplete
Ghidra receipts, changed inputs/outputs, altered analysis-contract fields, private
and sealed destinations, no overwrite, and rejection by the normal managed build.
They use fabricated input bytes and a fake generator; they do not translate the
game. Original-file hashing, PE parsing, IAT resolution and bounded helper
inspection are the separately executed read-only measurements above.

The next gates are a completed, audited private Ghidra export; real private C
generation; inspection of all emitted trap types and missing targets; and ARM64
object compilation. The recompiler may exit successfully while emitting
`RecompUnimplemented` traps, including undecoded control-flow paths, so its exit
status alone cannot certify coverage. Only after the instruction/runtime gaps and
genuine Steam integration are addressed can linking or gameplay become meaningful
validation targets. No such result is claimed here.
