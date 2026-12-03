# Physical device acceptance

No device has been connected or tested yet. Synthetic APKs must not be installed.
Set `ANDROID_SERIAL` if multiple ADB devices are attached. Enable USB debugging
and authorize the Mac on the phone. Scripts never uninstall apps or clear data.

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
