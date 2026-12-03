# Upstream reproducibility and redistribution review

Inspected on 2026-12-03. Baseline: `f37ac9c70cf7eddc52e7fe9cab23b6709e2d0c5a` (`master`). This is an evidence report, not a declaration of Steam compatibility.

## Confirmed source facts

| Item | Finding |
| --- | --- |
| Claimed supported edition | README identifies GOG Spore Collection 3.1.0.22; `tools/recomp/game.py` selects Galactic Adventures. |
| Executable reference | `re/target.sha256`: `dc04aee5a3debc3f1ad4c1a937460e99a29b9bd3bc285008be83615dd5e59a37`, `SporebinEP1/SporeApp.exe`. |
| Initial function metadata | `re/decomp/functions.csv` is mandatory and absent; `.gitignore` excludes `re/decomp/`. No occurrence was found in the cloned reachable history. |
| Supplemental entries | `extra_functions.txt` is absent but optional to the recompiler. `data_entries.py` generates candidates only after an initial CSV exists. |
| Original export tooling | Comments reference `tools/ghidra/ExportFunctions.java`; it is absent at baseline. `tools/modapi_names.py` references another absent Ghidra script. |
| Dependencies | Recompiler imports Capstone and pefile; upstream has no pinned Python dependency file. Native dependencies include SDL2 2.30.9, DXVK 2.5.3, optional DXVK-native 1.9.2b and Turnip/adrenotools. |
| Public releases | Eight releases, v0.1.0 through v0.1.7, expose APKs; inspected release assets contain no function CSV or Ghidra database. |
| License | No tracked LICENSE/COPYING file or license grant in README was found. GitHub repository API reports `license: null`. |
| Steam support | No Steam binary profile or Steam validation evidence was found. `src/native/stubs.cpp` implements GOG-specific replacement Steam imports with constant success/ownership responses; these are not authenticated Steam support and must not be reused for the Steam edition. |

The clean published checkout is **not sufficient to reproduce the original game compilation using the documented commands**: the private game executable and initial analysis metadata are missing. Creating a new exporter addresses the tooling gap, but does not reproduce unknown upstream manual analysis fixes or prove complete function coverage.

The recompiler README says `re/functions.csv`, while Spore's actual configuration says `re/decomp/functions.csv`; configuration is authoritative. The related public `VinTeRuS/proto-re` tree has a different game's `re/functions.csv`, not Spore metadata, and no matching exporter found in that tree. Prototype addresses cannot be reused for Spore. The guessed standalone `VinTeRuS/x86recomp` remote was not accessible anonymously; no resources from it were assumed available.

## History and issue evidence

The latest release is [v0.1.7](https://github.com/VinTeRuS/spore-re/releases/tag/v0.1.7), published 2026-12-01. Its fix clamps texture LOD handling after driver crashes reported in [#31](https://github.com/VinTeRuS/spore-re/issues/31) and [#33](https://github.com/VinTeRuS/spore-re/issues/33). The preceding release adds DXVK 1.9.2 selection for Adreno 8xx. These are pertinent regressions to recheck on the target phone, not evidence of target-device support.

[v0.1.3](https://github.com/VinTeRuS/spore-re/releases/tag/v0.1.3) says Galactic Adventures detection and its menu entry were restored, and fixes space flight. The current README's statement that the menu entry is missing is stale relative to that release and commit `b8963d7`. Source/release evidence takes precedence over copying that old limitation.

The issues API returned issues #1 through #33. Their titles/bodies primarily concern graphics, controls, storage and device crashes; no initial metadata delivery or Steam implementation was found in the inspected issue bodies. This was not an exhaustive review of every comment or external attachment. No upstream issue/comment/PR was posted.

## License and publication boundaries

The repository is publicly viewable but an open-source license grant has not been identified. Preserve the author credits and existing notices; do not add a blanket license purporting to license upstream code. GitHub distinguishes its public-repository viewing/forking rights from a general software license in its [licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) and [Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#d-user-generated-content). Broader redistribution permissions remain unresolved and should be clarified with the maintainer before releases or distribution outside the authorized development workflow.

The user's Steam ownership permits neither assuming another edition's entitlement nor copying another owner's executable. Keep game files, metadata, generated game C, compiled game-bearing artifacts, credentials and signing keys out of Git and public CI. A release APK being publicly downloadable is not a substitute for establishing a reproducible authorized Steam build. No release is published by this work.

## Steam feasibility and legitimate alternatives

The downloaded Steam executables have now been inspected without execution or modification. See [STEAM_FINDINGS.md](STEAM_FINDINGS.md) for measured structural evidence, the authentication/runtime blocker, and the distinction between upstream's GOG replacement imports and real Steam integration.

1. Download only entitled Windows content from Valve with interactive authentication. Preserve originals and record app/depot/manifest identifiers, file hashes and layout.
2. Inspect the real Steam PE version, import table, sections and executable hash. Do not assume that it is byte-identical to GOG or that ownership implies no runtime DRM dependency.
3. If the legitimate image is directly analyzable, create private Ghidra function metadata. Validate newly generated functions and supplementary entries; audit unsupported instructions and missing dispatch targets.
4. Construct a separate edition profile for helper addresses, CRT import slots and game-mode globals/object layout. The generic `find_helpers.py` requires a legitimate known reference image and reports ambiguous matches; it cannot prove full compatibility.
5. Inventory Steam runtime dependencies. Where authentication/protection requires unsupported components, seek an authorized vendor-supported route. Do not remove checks, invent license responses, or substitute unowned GOG files.
6. Independently improve acquisition, inventory, guards, build portability, tests and diagnostics while binary-specific work is blocked. Buying another edition is a user decision, not an assumed engineering workaround; it would not itself satisfy the Steam objective.

Full support remains unproven until native Android gameplay, rendering, audio, touch and save/load work with the user's actual entitled files. Missing metadata is a recoverable analysis/tooling problem in principle; DRM/runtime or licensing constraints cannot be resolved by changing the hash.
