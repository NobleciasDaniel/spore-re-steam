# Physical device acceptance

The owner connected and authorized the physical phone on **2026-12-03**.
Selected read-only ADB queries succeeded at **18:00:19 UTC**. During that initial
pass no executable or game was launched. The original standalone Vulkan probe
below subsequently ran at **18:04:52 UTC**. No APK was installed, and no settings,
logs or application data were changed. Synthetic APKs
must not be installed. Scripts never uninstall apps or clear data.

## Measured device capabilities

| Property | Observed value |
| --- | --- |
| Manufacturer / model | Samsung / SM-S948B |
| Android / API | Android 17 / API 37 |
| Application ABIs | `arm64-v8a`; 32-bit ABI list empty |
| SoC properties | `ro.soc.manufacturer=QTI`, `ro.soc.model=SM8850` |
| GPU renderer | Qualcomm Adreno 840 |
| OpenGL ES renderer version | 3.2; driver `V@0842.19.13` |
| Advertised Vulkan version | 1.4.0 (`android.hardware.vulkan.version=4210688`) |
| Vulkan features | Hardware level 1; compute feature advertised |
| OpenGL ES features | Android Extension Pack advertised |
| `/data` available storage | 595,880,564 KiB, approximately 568.28 GiB |
| Kernel-reported total RAM | 15,434,744 KiB, approximately 14.72 GiB |
| RAM available at measurement | 5,100,284 KiB, approximately 4.86 GiB |
| Swap total / free | Approximately 12.00 / 6.26 GiB |

These are point-in-time readings while the owner may use the phone. Available
RAM and storage can change. The table's Vulkan values are Android's feature
declarations; that initial pass did not create a Vulkan device or test the game's shaders,
extensions, rendering, performance or thermal behavior.

Evidence is private in
`$SPORE_PRIVATE_ROOT/reports/device-capabilities-20261203T180019Z.json`, created
with mode **0600**. Queries used explicit `adb -s` selection of the sole
authorized device; the serial is omitted from the report and this repository.
Evidence includes selected `getprop` keys, `pm list features`, the filtered
`GLES:` renderer line from SurfaceFlinger, `df -k /data`, and four selected
`/proc/meminfo` fields. No full property dump, package inventory or logcat was
collected.

The ARM64 ABI and reported graphics features fit the intended architecture but
do not establish Steam compatibility. The empty 32-bit ABI list means ordinary
Android applications cannot rely on a native 32-bit Android library path.
The original Windows PE32 executable still requires the recompiled/compatibility
environment and authentic Steam integration described in
[STEAM_RUNTIME_OPTIONS.md](STEAM_RUNTIME_OPTIONS.md). The existing Steam client
installation state was not inspected, and no login or runtime initialization
was attempted. Private generated C/object files are analysis artifacts, not a
playable APK or a device acceptance result.

## Actual Vulkan initialization probe

The original source [tools/android/vulkan_probe.c](tools/android/vulkan_probe.c)
was compiled with **NDK r28c / 28.2.13676358**, target
`aarch64-linux-android26`, C11, `-O2 -Wall -Wextra -Werror -fPIE -pie`, and
`-lvulkan`. ELF inspection confirmed AArch64 PIE; its dynamic dependencies are
`libvulkan.so` and the toolchain's system `libdl.so` / `libc.so`. No SDL, Steam,
game library, or proprietary input is involved.

The **9,720-byte** executable ran once on the authorized SM-S948B with **exit 0**
and empty stderr. It requested a baseline Vulkan 1.0 instance, queried physical
device properties/features/queue families, then created and destroyed a logical
device with one graphics queue. No optional device features or extensions were
enabled. These operations follow the Khronos
[instance](https://docs.vulkan.org/refpages/latest/refpages/source/vkCreateInstance.html)
and [device creation](https://docs.vulkan.org/refpages/latest/refpages/source/vkCreateDevice.html)
APIs.

| Probe observation | Result |
| --- | --- |
| Execution context | ADB shell UID 2000 |
| Instance creation | `VK_SUCCESS` |
| Physical devices enumerated | 1; Adreno 840 |
| Driver-reported physical-device API | Vulkan **1.4.295** |
| Maximum 2D image dimension | 16,384 |
| Features reported supported | Geometry shaders, tessellation, sampler anisotropy, BC texture compression |
| Queue families | 3; selected graphics family 0 reports 4 queues |
| Logical-device creation | `VK_SUCCESS` |
| Requested graphics queue | Non-null queue obtained |
| Cleanup | Logical device and instance destroyed; deployed executable and its empty directory removed |

The physical-device API version is a queried capability, not evidence that this
probe exercised all Vulkan 1.4 functionality. Successful initialization establishes
driver availability in the **ADB shell context**. Android application UIDs,
surface creation/presentation, SDL integration, game shaders, graphics correctness,
frame pacing and performance remain untested. No GPU work was submitted.

Deployment used a newly created `/data/local/tmp/spore-vulkan-probe-<random>`
directory with mode 0700 and explicit selection of the sole authorized device.
Cleanup deleted only this run's exact executable, removed its empty directory,
and verified the directory no longer existed. No root or additional privilege
was requested. The phone's serial is not retained in the report.

Private evidence:
`$SPORE_PRIVATE_ROOT/reports/device-vulkan-probe-20261203T180452Z.json` (**0600**).
The original-source SHA-256 is
`ca866ce29afc463a72fd35a21bf4846d8fc5bc6931ee3dcaa85b191240de1430`;
the private probe executable SHA-256 is
`634cbb7180798e970b8213e557bd906adad84d21d42a09b62d9027858c3adf7d`.
The binary remains private under `build/vulkan-probe/`; only its generic C source
is suitable for Git. The report includes commands with device selection redacted,
compiler flags, hashes, probe output and cleanup results.

## Pending gameplay acceptance

All game installation, startup, controls, rendering, gameplay, save/load, offline and
performance checks below remain **not run**. A genuine game APK must first pass
the source/runtime prerequisites; source-only test fixtures are insufficient.
Use explicit device selection if more than one device is attached, and retain
owner-controlled USB authorization.

Before installing, preserve existing Spore save files with the owner's consent.
Do not copy a new profile over a current save. If installation fails because an
existing app has a different signing key, stop: do not uninstall it automatically.

1. Run `adb devices -l`, record Android API/model, ABI and Vulkan features.
2. Verify the game APK with `scripts/verify-apk.sh /private/path/spore.apk`.
3. Run `scripts/install-device.sh /private/path/spore.apk`. SHA-256, signature,
   package and library checks establish structure only, not compatibility.
4. Copy verified game folders using a non-overwriting, reviewed file transfer.
   The default app location is `/sdcard/Spore`; existing data requires review.
5. Launch manually, grant requested file access, select Spanish and landscape.
6. Record startup, Vulkan renderer, sound, touch gestures, camera, UI scale,
   stage-specific controls and editor behavior.
7. Test cell, creature, tribal, civilization, space, Galactic Adventures,
   creature/other editors, and stage transitions. Use a new dedicated test save.
8. Save, close normally, restart, load and verify progress. Repeat offline with
   the Mac powered off to establish local execution.
9. With the app running, `scripts/collect-logs.sh` captures only its PID's logs
   plus selected device properties into private storage. It never clears logs.
10. Measure frame pacing, memory, loading time, temperatures and battery only
    after functional tests. Record settings and duration; compare equivalent runs.

Keep private logs, screenshots, saves, binaries and game-derived artifacts out of
Git and public CI. Report each item as pass/fail/not run, with reproduction steps.
