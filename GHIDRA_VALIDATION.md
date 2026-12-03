# Ghidra exporter validation on Apple Silicon

Validated on 2026-12-03 with real Ghidra APIs and headless analysis. No game files,
Steam account data, DRM tooling, or proprietary code were used. This extends the
synthetic Java-interface tests described in `METADATA.md`.

## Installed tools and verified downloads

The official [Ghidra 12.2 release](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.2_build)
was installed privately. Its release README requires JDK 25; the existing Android
Studio JBR 21.0.6 is therefore insufficient for this release. A native ARM64
[Eclipse Temurin 25.0.5.1+2 archive](https://github.com/adoptium/temurin25-binaries/releases/tag/jdk-25.0.5.1%2B2)
was extracted privately, following the supported [archive installation method](https://adoptium.net/installation/archives/).
No global Java installation, shell profile edit, or global macOS configuration
change was made.

| Archive | Bytes | Verified SHA-256 |
| --- | ---: | --- |
| `ghidra_12.2_PUBLIC_20261016.zip` | 569712708 | `2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67` |
| `OpenJDK25U-jdk_aarch64_mac_hotspot_25.0.5.1_2.tar.gz` | 136452381 | `248353ea41be39d5d2c1c67c7ce0ae4d1668966aacd0c5308464bc1be42f677b` |

Both complete download hashes matched the official GitHub release asset metadata;
the Ghidra hash also matched its release notes. Supported HTTP byte ranges were
used because the initial single-stream transfer was slow. Only completely
assembled, hash-verified archives were extracted. The initially attempted Adoptium
API request returned HTTP 403; the official Adoptium GitHub release worked.

Private installations:

```text
~/Developer/spore-private/tools/ghidra_12.2_PUBLIC
~/Developer/spore-private/tools/jdk-25.0.5.1+2/Contents/Home
```

Observed Java output:

```text
openjdk version "25.0.5.1" 2026-11-17 LTS
OpenJDK Runtime Environment Temurin-25.0.5.1+2 (build 25.0.5.1+2-LTS)
OpenJDK 64-Bit Server VM Temurin-25.0.5.1+2 (build 25.0.5.1+2-LTS, mixed mode, sharing)
```

`file .../bin/java` confirmed a Mach-O ARM64 executable.

## Native macOS components

The release does not include prebuilt macOS decompiler binaries. The initial
headless import compiled the exporter and emitted the expected CSV, but also
logged `os/mac_arm_64/decompile does not exist`. This was resolved with the release's
supported native build procedure, documented in its `docs/GettingStarted.md`:

```sh
PRIVATE="$HOME/Developer/spore-private"
GHIDRA_HOME="$PRIVATE/tools/ghidra_12.2_PUBLIC"
GHIDRA_JDK="$PRIVATE/tools/jdk-25.0.5.1+2/Contents/Home"
cd "$GHIDRA_HOME/support/gradle"
JAVA_HOME="$GHIDRA_JDK" GRADLE_USER_HOME="$PRIVATE/tools/gradle-user" \
  ./gradlew --no-daemon --max-workers=8 buildNatives
```

The bundled wrapper selected Gradle **9.8.0**, downloaded into the private Gradle
cache. The build completed successfully in **25 seconds**, with **14 tasks
executed**. `file` identified
`Ghidra/Features/Decompiler/build/os/mac_arm_64/decompile` as Mach-O ARM64.
The build also produced Sleigh, GNU demangler and LZFSE components. Gradle printed
native-access and future Gradle-10 deprecation warnings, but no build failure.
The complete build output is retained privately in
`reports/ghidra-validation/build-natives.log`.

## Synthetic PE fixtures

An original, dependency-free fixture was compiled locally:

```c
volatile int result;
__declspec(noinline) int add_values(int a, int b) { return a + b; }
__declspec(noinline) int multiply_values(int a, int b) { return a * b; }
void entry(void) {
    result = add_values(3, 4) + multiply_values(5, 6);
}
```

Commands used Apple Clang 17 and the already installed NDK 28.2.13676358 linker:

```sh
WORK="$PRIVATE/build-inputs/ghidra-validation"
NDK_BIN="$HOME/Library/Android/sdk/ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64/bin"
clang --target=i686-pc-windows-msvc -O0 -fno-stack-protector \
  -c "$WORK/fixture.c" -o "$WORK/fixture.obj"
"$NDK_BIN/lld-link" /machine:x86 /entry:entry /subsystem:console \
  /nodefaultlib /safeseh:no /base:0x400000 /timestamp:0 \
  "/out:$WORK/fixture.exe" "$WORK/fixture.obj"
```

`file` confirmed PE32 / Intel 80386. The image has base `0x400000` and entry RVA
`0x1040`. Independent `llvm-objdump` inspection showed the three functions at
`0x401000`, `0x401020`, and `0x401040`, with extents 17, 18, and 66 bytes.
The timestamp was explicitly zeroed for reproducibility. A second fixture was
built with the `x86_64-pc-windows-msvc` target and `/machine:x64` for rejection
coverage. Neither Windows executable was executed.

| Input | SHA-256 |
| --- | --- |
| PE32 `fixture.exe` | `84d61cb1afb862e2c998e887cb5ffdaf998f486d80e9ae25e33a23336182fada` |
| PE32+ `fixture64.exe` | `fbca12a4f7fe5b1c46ca7ee8dd0d423b23130c928e9a6abffe9ff228b4c4a2c7` |
| Tested `ExportFunctions.java` | `03488678749b65491734e80ee3def84abb4cb30bcc6b81417ab39f2308144411` |

The exporter was copied unchanged to a private scripts directory; its hash matched
the repository source before and after execution. Ghidra compiled that source
against its actual shipped APIs. The exporter and runtime were not modified to
obtain a passing result.

## Successful headless run

A fresh project was analyzed after native components were built, preserving the
initial project and report. No analyzer options were overridden. Java user
preferences and script compilation state were redirected to a private directory
using `-Duser.home`; the operating system `HOME` was not changed. Ghidra also used
its ordinary system temporary cache for these synthetic inputs.

```sh
mkdir -p "$WORK/projects" "$WORK/scripts" "$WORK/user" "$WORK/exports"
cp "$HOME/Developer/spore-re-steam/tools/ghidra/ExportFunctions.java" "$WORK/scripts/"
JAVA_HOME="$GHIDRA_JDK" JAVA_TOOL_OPTIONS="-Duser.home=$WORK/user" \
  "$GHIDRA_HOME/support/analyzeHeadless" \
  "$WORK/projects" synthetic-pe32-native \
  -import "$WORK/fixture.exe" \
  -scriptPath "$WORK/scripts" \
  -postScript ExportFunctions.java "$WORK/exports/functions-native.csv" \
  -log "$PRIVATE/reports/ghidra-validation/headless-native.log" \
  -scriptlog "$PRIVATE/reports/ghidra-validation/export-native.log"
```

Choose new project and export names when rerunning; existing exports are preserved.
The actual run exited **0** and logged successful analysis, script execution,
post-analysis and import. The native run contained **no ERROR entries**. Two
warnings about leading underscores in Ghidra's bundled no-return-function names
remained; missing debug information was also reported for this intentionally
stripped fixture.

Exact CSV output:

```csv
address,size,thunk,name
00401000,17,false,FUN_00401000
00401020,18,false,FUN_00401020
00401040,66,false,entry
```

Its SHA-256 is
`8be03f7019df938d6c7e4ac5f4a845d7ee25c08c9abf99689ba127b7f5b57f26`.
An exact-row assertion passed, verifying the expected addresses, body sizes,
four-column schema and lowercase non-thunk values. The result was byte-identical
to the initial export before native components were built.

## Negative cases executed in real Ghidra

| Case | Observed script behavior | Artifact check |
| --- | --- | --- |
| Existing output | Refused overwrite | Original SHA-256 unchanged |
| Relative destination | Required an absolute path | No output created |
| Destination under synthetic `.git` directory | Refused Git storage | No output created |
| x86-64 PE32+ input | Required x86 PE32 | No output created |

The same PE32 project was reopened with `-process fixture.exe -noanalysis` for
path tests. PE32+ rejection used a separate project imported without analysis.
Logs and `negative-tests.json` are under the private reports directory.

**Ghidra returned process exit code 0 even when the post-script threw an
exception.** The rejection was visible as `REPORT SCRIPT ERROR` in the log.
Automation must inspect logs and validate the expected output file, schema,
function count and provenance; process exit alone does not establish export
success. The negative tests checked both the expected exception and absence or
preservation of the output.

## Scope and remaining validation

Confirmed: actual Java API compatibility with Ghidra 12.2, native Apple Silicon
Ghidra components, headless PE32 import and analysis, correct fixture function
export, and the negative behaviors above. The complete tool installation and all
fixtures, analysis databases, generated classes, CSVs and logs remain private.

Not established: coverage on Spore, equivalence to upstream's missing function
metadata, correctness of edition-specific addresses, game recompilation, Steam
runtime compatibility, or Android gameplay. Ghidra finding three straightforward
fixture functions does not resolve these game-specific requirements.
