"""Device-tool safety contracts with synthetic APKs and mocked SDK/ADB only."""
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class DeviceToolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.bin = self.folder / "bin"
        self.bin.mkdir()
        self.log = self.folder / "adb-calls.txt"
        for name, body in {
            "javac": "exit 0",
            "apksigner": "exit 0",
            "zipalign": "exit 0",
            "aapt2": "echo \"package: name='com.sporere.game' versionCode='1'\"",
            "adb": '''printf '%s\\n' "$*" >> "$TEST_ADB_LOG"
case "$1" in
  get-state) [ "$TEST_ADB_MODE" != unavailable ] || exit 1; echo device ;;
  shell) if [ "$TEST_ADB_MODE" = incompatible ]; then echo armeabi-v7a; else echo arm64-v8a; fi ;;
  install) [ "$TEST_ADB_MODE" != install-failure ] ;;
  *) exit 9 ;;
esac''',
        }.items():
            path = self.bin / name
            path.write_text("#!/bin/sh\n" + body + "\n")
            path.chmod(0o755)
        self.env = {**os.environ, "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
                    "JAVA_HOME": str(self.folder), "BUILD_TOOLS": str(self.bin),
                    "TEST_ADB_LOG": str(self.log), "TEST_ADB_MODE": "unavailable"}

    def apk(self, include_runtime=True, valid_elf=True):
        path = self.folder / "synthetic.apk"
        with zipfile.ZipFile(path, "w") as apk:
            apk.writestr("AndroidManifest.xml", b"synthetic manifest")
            if include_runtime:
                apk.writestr("classes.dex", b"synthetic dex")
                header = bytearray(64)
                header[:6] = b"\x7fELF\x02\x01" if valid_elf else b"BADHDR"
                struct.pack_into("<H", header, 18, 183)
                for name in ("libmain.so", "libmain_v80.so", "libSDL2.so", "libdxvk_d3d9.so"):
                    apk.writestr("lib/arm64-v8a/" + name, header)
        return path

    def run_script(self, script, *args):
        return subprocess.run(["/bin/bash", str(ROOT / "scripts" / script), *map(str, args)],
                              env=self.env, capture_output=True, text=True)

    def test_verify_requires_existing_apk(self):
        for args in ((), (self.folder / "missing.apk",)):
            result = self.run_script("verify-apk.sh", *args)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Usage", result.stderr)

    def test_resource_only_smoke_apk_is_rejected(self):
        result = self.run_script("verify-apk.sh", self.apk(include_runtime=False))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing APK entries", result.stderr)

    def test_structural_arm64_fixture_is_accepted_without_claiming_gameplay(self):
        result = self.run_script("verify-apk.sh", self.apk())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("gameplay remains unverified", result.stdout)

    def test_wrong_elf_header_is_rejected(self):
        result = self.run_script("verify-apk.sh", self.apk(valid_elf=False))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Not an ELF64 AArch64 library", result.stderr)

    def test_install_missing_apk_never_calls_adb(self):
        result = self.run_script("install-device.sh", self.folder / "missing.apk")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())

    def test_install_unavailable_device_never_installs(self):
        result = self.run_script("install-device.sh", self.apk())
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.log.read_text().splitlines(), ["get-state"])

    def test_install_wrong_architecture_never_installs(self):
        self.env["TEST_ADB_MODE"] = "incompatible"
        result = self.run_script("install-device.sh", self.apk())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Target must support arm64-v8a", result.stderr)
        self.assertNotIn("install", self.log.read_text())

    def test_install_failure_is_propagated_without_data_reset(self):
        self.env["TEST_ADB_MODE"] = "install-failure"
        result = self.run_script("install-device.sh", self.apk())
        self.assertNotEqual(result.returncode, 0)
        calls = self.log.read_text().splitlines()
        self.assertEqual(calls, ["get-state", "shell getprop ro.product.cpu.abilist", "install -r " + str(self.folder / "synthetic.apk")])
        self.assertNotIn("Installed without clearing", result.stdout)


if __name__ == "__main__":
    unittest.main()
