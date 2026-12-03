# Authentication-preserving execution: architecture assessment

Reviewed 2026-12-03 against the current source and the read-only Steam structural findings. The objective remains the entitled Steam edition running locally on Android. No GOG substitution, protection removal, executable unpacking, memory-image extraction, authentication mock, or guard change is proposed or performed here.

**Finding:** original authentication and CPU translation are separate requirements. A general execution environment could in principle translate instructions while leaving the original protection and its decisions intact. This port currently provides neither that execution environment nor real Steam client integration. Authenticating once on the development Mac does not establish that a persistent Android AOT artifact preserves the original protection.

## What the current code actually does

The graph identified the functions below; source inspection resolved macro-defined Win32 handlers and the excluded `third_party` recompiler. The graph's outbound call trace for `main` returned no callees, so it was not treated as proof that calls were absent.

| Component | Observed behavior | Consequence for a protected executable |
| --- | --- | --- |
| `third_party/x86recomp/tools/recomp.py`, `FunctionCompiler` | Decodes PE file bytes with Capstone before compilation; emits C functions and an address table. | The emitted semantics describe those input bytes. Startup-created or subsequently changed instructions need a separate execution mechanism or proven equivalent translation. |
| `src/native/main.cpp`, `main` | Loads the image, initializes its TLS, calls TLS callbacks, then calls the PE entry through `GuestCall`. | Preserving original startup means retaining this ordering and executing every required guest instruction, including startup outside the main game code. A jump directly to a game entry would not establish preservation. |
| `src/native/loader.cpp`, `LoadImage` | Maps sections read/write, applies HIGHLOW relocations, replaces IAT entries with host import slots, and records a single image's TLS template. | Mapping a PE is not execution or a complete Windows loader. Multiple real DLLs need dependency ordering, relocation, TLS, entry-point and teardown semantics. |
| `src/native/runtime.cpp`, `RecompLookup` / `RecompDispatch` | Uses a once-built VA-to-host-function table. It checks generated functions before inspecting limited jump thunks; unknown non-import targets terminate. | There is no interpreter/JIT fallback and no check that the bytes at a compiled address still match the translated code. |
| `third_party/x86recomp/runtime/runtime.h`, `RecompDirect` | Returns true in the native flat-memory configuration. Emitted direct calls and tail calls can call `f_<address>` directly. | Adding checks only to `RecompDispatch` would leave direct execution paths unchecked. |
| `runtime.h` memory writers; `src/native/msvcrt.cpp` memory imports | Write guest memory through stores or native `memmove`/`memset`. | Changes do not invalidate generated functions. A code-coherence design must cover host writes as well as translated guest stores. |
| `src/native/kernel32.cpp`, `LoadLibraryA` / `GetProcAddress` | Allowlisted DLL names receive synthetic module handles; exports resolve to registered host handlers. | A `steam_api.dll` name in the allowlist does not load or execute the supplied DLL, its dependencies, or a Steam client. |
| `src/native/stubs.cpp`, Steam handlers | GOG replacement behavior includes constant success and ownership/DLC answers. | These handlers cannot serve as the Steam authentication path. |

Generated `g_recomp_entries` includes entry-byte metadata for the related patching workflow, but no reference to it was found in `src/native`. It is not a current native code-validity check. Build provenance verifies input/output files; it does not prove runtime authentication or instruction-cache coherence.

## Requirements for preserving original execution

### Startup, DLLs and the real client

The actual wrapper must reach its ordinary decisions through the real supported execution environment. TLS callbacks, entry code, imports, exceptions, threads, and any additional runtime-generated instruction paths must execute with correct semantics. No startup trace of these Steam executables has been collected, so their complete dynamic dependency set remains unknown.

A genuine DLL route needs PE modules and their 32-bit ABIs, callbacks, process/thread state, and any additional libraries they load. A vendor-supported native API bridge, if one exists for this target and use, instead needs exact interface-version, structure, callback, and pointer-width adaptation. Neither route is established by forwarding three imported function names. The existing shifted guest-memory window also prevents treating a guest pointer as an ordinary native Steam API pointer.

The original client must provide the applicable account/app context and preserve its actual success, failure, offline, and lifecycle behavior. Valve documents a running Steam client and licensed account context for API initialization. This is distinct from SteamCMD content acquisition. [Steamworks API initialization](https://partner.steamgames.com/doc/sdk/api).

Potential process services include module discovery, process launch, synchronization, shared memory or other IPC, and callback delivery. **These are categories to verify, not a measured claim that this game's wrapper uses a particular IPC transport.** The native shim has no generic real-DLL loader/client bridge; `OpenProcess` assumes the game opens itself. `VirtualAlloc` does not implement all allocation/protection flags; no `VirtualProtect` or `FlushInstructionCache` handler was found. Exception handlers are partial, with most `RaiseException` calls terminating. A full environment must faithfully implement needed behavior rather than report success to get past it.

### Guest code and memory coherence

For a hybrid/AOT design, generated code is usable only when its instruction semantics match the current guest code and execution state. A correct design would need to account for:

- Changed code bytes, loaded/unloaded/rebased modules, reused addresses, and runtime-created code. Identity must include module/image provenance and relevant address/layout assumptions, not just a virtual address.
- All entry paths: direct calls, indirect calls, tail calls, callbacks, returns, exception continuations, and branches within a translated region. Validating only at function entry is insufficient when a running region changes code it later reaches.
- Writes from translated stores, CRT bulk copies, file/device reads into guest buffers, loader/IAT operations, and other host services. Watching only `W32` misses native memory writes.
- Cross-thread publication and invalidation, safe retirement of host code already executing, and preservation of guest memory ordering. Host instruction-cache maintenance and guest code identity are separate concerns.
- Coherent CPU state across interpreter, translated code, and native callbacks, including flags, SIMD/x87 state, stack, TLS, faults, and the original program's control flow.

These requirements apply to legitimate self-modifying programs too; their feasibility can be tested with original toy programs without inspecting protected game instructions. They are substantial runtime changes, not evidence that protection must be removed.

## AOT versus dynamic execution

| Route | Assessment |
| --- | --- |
| Current static pipeline over the stock Steam files | Not supported. Protected-looking input and missing startup/runtime support remain; changing the accepted hash supplies neither. |
| Authenticate once, then persist a translated game body | Not established as protection-preserving. A successful development-machine session is not an authentication mechanism for later Android sessions. Persisted code must not become an alternate path around the original decisions or required startup effects. This assessment does not extract such a body or propose saving process memory. |
| AOT translation of stable, authorized analyzable regions with a faithful runtime | Possible as an architectural concept, conditional on an authorized source of the regions, exact runtime code identity, and original checks remaining effective at every point where the program requires them. No compatible artifact or integration has been demonstrated. |
| Generic interpreter/dynamic translator executing the unchanged original program and genuine client environment | The most direct semantic model for preserving startup and runtime-created code, in principle. It still needs complete required OS/client behavior and Android feasibility evidence. An AOT-compiled interpreter is an AOT runtime, not a statically recompiled Spore game. |

A persistent translation cache is not automatically a bypass, nor automatically safe: it needs both code-coherence validation and evidence that reuse preserves the original authentication/control-flow semantics. A new local boolean check placed in front of a cached payload is not a substitute for that evidence. No claim is made that every startup requires an online login; permitted offline behavior must match the real client.

Valve's wrapper documentation confirms ownership enforcement and obfuscation, but does not establish equivalence of a transformed artifact. [Steam DRM](https://partner.steamgames.com/doc/features/drm). Official Steam Frame Android APK deployment also does not by itself supply a phone-compatible client/runtime bridge for this application. [Steam Frame APK deployment](https://partner.steamgames.com/doc/steamhardware/steamframe/apk_upload).

## Concrete test gates and unknowns

The following are proposed gates, **not executed test results**. All initial fixtures should be source-authored, unprotected programs with no Steam credentials or game bytes.

| Gate | Feasible experiment | Required evidence |
| --- | --- | --- |
| Static-code coherence | Compile a toy function, modify its guest instruction bytes through a store and a native bulk copy, then reach it through direct and indirect calls. | Demonstrate current stale-code behavior and specify correct replacement/invalidation semantics. No claim that the existing runtime passes. |
| Runtime-created code | A toy program creates code in allocated memory, invokes it, changes it, then reuses the address after release. | A candidate runtime executes the new semantics or fails explicitly; it never silently runs a previous translation. |
| Concurrent modification | Source-authored threads publish a modified callable region with synchronization. | Correct visibility and no use of retired translations, including callbacks and in-flight execution. |
| Loader and ABI | Two toy DLLs exercise imports, TLS callbacks, initialization order, exceptions, and callbacks across module boundaries. | Compare results with a normal Windows reference; identify actual missing primitives independently of Steam. |
| Cross-process services | An ordinary toy client/server exercises the documented OS services a candidate environment provides. | Correct shared state, synchronization, process identity, and failure propagation. No replication of Steam protocol or credentials. |
| Genuine stock startup | Once an appropriate local execution environment is available, launch the untouched entitled game through the genuine client using normal interaction. | Record only normal startup/gameplay outcome and non-sensitive diagnostics. No memory capture, decrypted-code export, token extraction, or original modification. A Mac-only success would be a baseline, not Android acceptance. |
| Original failure/offline behavior | On an established supported route, compare ordinary client lifecycle outcomes using its normal UI and documented offline behavior. | Preserve vendor outcomes rather than replacing them; do not infer a universal online requirement. |
| Persistent artifact | Only if an authorized artifact mechanism and compatible runtime are identified. | Demonstrate that reuse cannot skip required original initialization/checks and that changed inputs invalidate it. Without such evidence, keep persistent game AOT unsupported. |

Remaining unknowns are the exact protected-startup behavior, full dynamically loaded DLL/client requirements, a genuine compatible on-device runtime, any permitted persistent-artifact mechanism, and correctness/performance on the target phone. The next useful engineering work is generic source-only runtime experiments plus investigation of an original-authentication execution environment. Steam guards and original files remain unchanged until evidence supports a separate implementation.
