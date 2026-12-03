# Candidate upstream contributions

No upstream PR or release has been submitted. These source-only changes can be
reviewed independently after the owner authorizes a contribution:

1. Portable SDK/NDK/JDK discovery, Bash3.2/BSD fixes and correct NDK host selection.
2. Pinned dependency revisions, idempotent patch checks and incremental DXVK.
3. APK packaging safety, signature/alignment verification and checksum generation.
4. Spanish frontend localization and asynchronous executable identity diagnostics.
5. The missing Ghidra exporter, with explicit analysis-coverage limitations and
   actual Ghidra12.2 verification evidence.
6. Source-only synthetic CI and the existing SIMD harness results on Rosetta.

Keep Steam acquisition/inventory tooling as a separate discussion from actual
Steam runtime support. The acquired protected Steam images are unsupported, and
the upstream GOG Steam API replacements do not constitute real authentication.

Questions for the maintainer, prepared but not sent:

- What source license and third-party redistribution conditions apply?
- Can the original Ghidra analysis settings, function-export provenance and
  manual correction procedure be documented without distributing game code?
- Which supported, legally obtainable exact executable builds are intended?
- Would focused macOS, Spanish UI and diagnostic patches be welcome separately?

Do not attach private executables, disassembly, generated C, APKs, accounts,
purchase information, signing keys, saves or device logs to public discussions.
