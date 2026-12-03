"""Host discovery contract tests; synthetic NDKs contain no game content."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "scripts" / "build-common.sh"


class BuildPortabilityTests(unittest.TestCase):
    def shell(self, code, *args, env=None):
        clean = os.environ.copy()
        for name in ("NDK", "ANDROID_NDK_HOME", "ANDROID_NDK_LATEST_HOME", "ANDROID_HOME", "ANDROID_SDK_ROOT", "JOBS"):
            clean.pop(name, None)
        clean.update(env or {})
        return subprocess.run(["/bin/bash", "-c", 'source "$1"; shift; ' + code, "test", str(HELPER), *map(str, args)],
                              env=clean, text=True, capture_output=True)

    def make_ndk(self, root, tag):
        root = Path(root)
        (root / "source.properties").write_text("Pkg.Revision = 28.2.13676358\n")
        compiler = root / "toolchains/llvm/prebuilt" / tag / "bin/clang"
        compiler.parent.mkdir(parents=True, exist_ok=True)
        compiler.write_text("#!/bin/sh\nexit 0\n")
        compiler.chmod(0o755)
        return str(compiler.parent)

    def test_darwin_arm64_accepts_universal_directory(self):
        with tempfile.TemporaryDirectory(prefix="ndk with spaces ") as folder:
            expected = self.make_ndk(folder, "darwin-x86_64")
            result = self.shell('spore_toolchain "$1" Darwin arm64', folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)

    def test_darwin_arm64_prefers_native_directory_when_available(self):
        with tempfile.TemporaryDirectory() as folder:
            self.make_ndk(folder, "darwin-x86_64")
            expected = self.make_ndk(folder, "darwin-arm64")
            result = self.shell('spore_toolchain "$1" Darwin arm64', folder)
            self.assertEqual(result.stdout.strip(), expected)

    def test_linux_x86_64_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            expected = self.make_ndk(folder, "linux-x86_64")
            result = self.shell('spore_toolchain "$1" Linux x86_64', folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), expected)

    def test_linux_arm64_fails_explicitly(self):
        result = self.shell('spore_toolchain /nonexistent Linux aarch64')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unsupported NDK host", result.stderr)

    def test_missing_compiler_fails(self):
        result = self.shell('spore_toolchain /nonexistent Darwin arm64')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing NDK compiler", result.stderr)

    def test_missing_ndk_fails(self):
        result = self.shell("spore_ndk", env={"NDK": "/nonexistent"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Android NDK missing", result.stderr)

    def test_explicit_ndk_takes_precedence(self):
        with tempfile.TemporaryDirectory() as folder:
            self.make_ndk(folder, "darwin-x86_64")
            result = self.shell("spore_ndk", env={"NDK": folder, "ANDROID_NDK_HOME": "/nonexistent"})
            self.assertEqual(result.stdout.strip(), folder)

    def test_sdk_override(self):
        for setting in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
            result = self.shell("spore_sdk", env={setting: "/sdk with spaces"})
            self.assertEqual(result.stdout.strip(), "/sdk with spaces")

    def test_jobs_override_and_validation(self):
        self.assertEqual(self.shell("spore_jobs", env={"JOBS": "3"}).stdout.strip(), "3")
        for value in ("0", "00", "-1", "eight"):
            self.assertNotEqual(self.shell("spore_jobs", env={"JOBS": value}).returncode, 0)

    def test_absolute_path_does_not_require_existing_directory(self):
        result = self.shell('spore_abspath "$1"', "missing dir/nested")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(Path("missing dir/nested").absolute()))

    def test_apk_output_rejects_dangerous_cleanup_roots(self):
        for path in ("/", str(Path.home()), str(ROOT), str(ROOT.parent), str(ROOT / "android")):
            result = self.shell('spore_apk_output "$1" "$2"', path, ROOT)
            self.assertNotEqual(result.returncode, 0, path)

    def test_apk_output_accepts_dedicated_private_or_default_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            for path in (Path(folder) / "apk", ROOT / "build/apk"):
                result = self.shell('spore_apk_output "$1" "$2"', path, ROOT)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), str(path.resolve()))

    def test_apk_output_rejects_symlink_to_repository_root(self):
        with tempfile.TemporaryDirectory() as folder:
            link = Path(folder) / "output"
            link.symlink_to(ROOT, target_is_directory=True)
            result = self.shell('spore_apk_output "$1" "$2"', link, ROOT)
            self.assertNotEqual(result.returncode, 0)

    def test_scripts_parse_with_system_bash(self):
        for path in [HELPER, ROOT / "scripts/toolchain-smoke.sh", *sorted((ROOT / "android").glob("build*.sh")), ROOT / "android/pgo.sh"]:
            result = subprocess.run(["/bin/bash", "-n", str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{path}: {result.stderr}")

    def test_smoke_help_does_not_need_toolchain(self):
        result = subprocess.run(["/bin/bash", str(ROOT / "scripts/toolchain-smoke.sh"), "--help"],
                                env={**os.environ, "NDK": "/nonexistent"}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No game content", result.stdout)


if __name__ == "__main__":
    unittest.main()
