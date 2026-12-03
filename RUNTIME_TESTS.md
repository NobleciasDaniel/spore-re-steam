# Runtime test evidence

Test date: 2026-12-03. These are source-only runtime tests. No game executable,
assets, generated game code, Steam authentication or Android device was used.

## Upstream SIMD differential harness on macOS

The unchanged upstream `third_party/x86recomp/tests/simd_test.c` was compiled as
an x86_64 macOS executable with Apple Clang and executed through installed Rosetta
on the Apple Silicon host. This harness compares portable SIMD helpers against
MMX/SSE2 intrinsic results, using deterministic random and edge-case inputs.

Environment observed:

- macOS 26.6.2, Darwin 25.6.0, ARM64 host.
- Apple Clang 17.0.0 (`clang-1700.4.4.1`) from Xcode.
- `/usr/bin/arch -x86_64 /usr/sbin/sysctl -in sysctl.proc_translated` returned `1`.
- Upstream baseline: `f37ac9c70cf7eddc52e7fe9cab23b6709e2d0c5a`.
- `git diff` for both test source and SIMD runtime header was empty.

Executed from the repository root:

```sh
mkdir -p "$HOME/Developer/spore-private/artifacts/runtime-tests"
clang -arch x86_64 -O1 -msse2 \
  -o "$HOME/Developer/spore-private/artifacts/runtime-tests/simd_test-macos-x86_64" \
  third_party/x86recomp/tests/simd_test.c -lm
file "$HOME/Developer/spore-private/artifacts/runtime-tests/simd_test-macos-x86_64"
/usr/bin/arch -x86_64 \
  "$HOME/Developer/spore-private/artifacts/runtime-tests/simd_test-macos-x86_64"
```

Compilation succeeded without diagnostics. `file` identified a `Mach-O 64-bit
executable x86_64`. The test exited **0** and printed exactly:

```text
OK: 0 failures (200000 iterations x 61 ops)
```

Inputs, SHA-256:

| File | SHA-256 |
| --- | --- |
| `third_party/x86recomp/tests/simd_test.c` | `e1002e407aa16aa6a4e2ad9d38655ca54b8e0b3697e5f9e41d3bfc7ade8c4f32` |
| `third_party/x86recomp/runtime/runtime_simd.h` | `6261032cecc4797ed227aed7d238bb912f830a048767ae4a62f85d63a7d7d567` |

The binary remains outside the source repository in private artifacts. No runtime
implementation or harness was modified to obtain this result.

### Interpretation and limits

This is a successful differential test of the upstream portable helper behavior
in an x86_64 process translated by Rosetta. Its hardware-intrinsic reference is
also translated by Rosetta; it is not an independent run on physical x86 hardware.
It does not test the ARM64-native Android build, compiler-specific ARM64 behavior,
Win32 compatibility, rendering, game edition compatibility, or gameplay. The
harness's printed operation count is reproduced as-is; it is not a benchmark.
A direct ARM64 compilation of this x86-intrinsic harness is not a valid replacement.

## Linux execution availability

Read-only checks found Docker CLI **28.1.1**, build `4eba377`. The following
command failed with exit code **1**:

```sh
docker info --format '{{.ServerVersion}} {{.OSType}} {{.Architecture}}'
```

Docker reported that it could not connect to the daemon at the user's
`.docker/run/docker.sock` and asked whether the daemon was running. No Docker
engine, Linux VM or container was started; no image was downloaded. Free disk at
inspection was approximately **8.3 GiB**. Linux build/runtime compatibility remains
unverified in this session. Once a suitable Linux host is available, upstream's
x86_64 test command is:

```sh
cc -O1 -msse2 -o /private/artifacts/simd_test \
  third_party/x86recomp/tests/simd_test.c -lm
/private/artifacts/simd_test
```

Use an actual writable private output directory. This Linux command is documented
for later execution, not reported as passed.
