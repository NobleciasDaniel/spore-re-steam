"""Run the production edition helper on synthetic files in a real JVM."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "android/java/com/sporere/game/GameEdition.java"


class AndroidEditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        candidates = [Path(os.environ.get("JAVA_HOME", "/nonexistent")) / "bin",
                      Path("/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin")]
        cls.java = cls.javac = None
        for directory in candidates:
            if (directory / "java").is_file() and (directory / "javac").is_file():
                cls.java, cls.javac = str(directory / "java"), str(directory / "javac")
                break
        if cls.java is None:
            cls.java, cls.javac = shutil.which("java"), shutil.which("javac")
        if not cls.java or not cls.javac:
            raise unittest.SkipTest("A JDK is required for real Java helper tests")
        probe = subprocess.run([cls.javac, "-version"], capture_output=True)
        if probe.returncode:
            raise unittest.SkipTest("No working JDK; set JAVA_HOME")
        cls.temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.output = Path(cls.temporary.name)
        harness = cls.output / "EditionHarness.java"
        harness.write_text('''package com.sporere.game;
import java.io.File;
import java.io.IOException;
import java.io.InterruptedIOException;
public class EditionHarness {
    public static void main(String[] args) throws Exception {
        if (args[0].equals("profile")) {
            System.out.println(GameEdition.SUPPORTED_SHA256);
            System.out.println(GameEdition.supported(GameEdition.SUPPORTED_SHA256));
            System.out.println(GameEdition.supported(null));
            return;
        }
        if (args[0].equals("supports")) {
            System.out.println(GameEdition.supported(args[1]));
            return;
        }
        if (args[0].equals("cancel")) Thread.currentThread().interrupt();
        try {
            String hash = GameEdition.sha256(new File(args[1]));
            System.out.println(hash);
            System.out.println(GameEdition.supported(hash));
        } catch (InterruptedIOException expected) {
            System.out.println("cancelled");
        } catch (IOException expected) {
            System.out.println("unreadable");
        }
    }
}
''')
        result = subprocess.run([cls.javac, "--release", "11", "-d", str(cls.output), str(SOURCE), str(harness)],
                                capture_output=True, text=True)
        if result.returncode:
            raise AssertionError("Production helper did not compile: " + result.stderr)

    def invoke(self, mode, path=None):
        args = [self.java, "-cp", str(self.output), "com.sporere.game.EditionHarness", mode]
        if path is not None:
            args.append(str(path))
        result = subprocess.run(args, capture_output=True, text=True, check=True)
        return result.stdout.splitlines()

    def test_profile_matches_host_configuration(self):
        profile = json.loads((ROOT / "config/editions.json").read_text())["profiles"][0]
        self.assertEqual(self.invoke("profile"), [profile["sha256"], "true", "false"])

    def test_observed_steam_editions_remain_rejected_by_android(self):
        editions = json.loads((ROOT / "config/editions.json").read_text())
        for observed in editions["observed_images"]:
            with self.subTest(edition=observed["id"]):
                self.assertEqual(self.invoke("supports", observed["sha256"]), ["false"])

    def test_unknown_binary_is_rejected_with_correct_hash(self):
        fixture = self.output / "unknown.exe"
        data = b"synthetic executable fixture; contains no game code" * 10000
        fixture.write_bytes(data)
        self.assertEqual(self.invoke("hash", fixture), [hashlib.sha256(data).hexdigest(), "false"])

    def test_empty_file_is_rejected(self):
        fixture = self.output / "empty.exe"
        fixture.write_bytes(b"")
        self.assertEqual(self.invoke("hash", fixture), [hashlib.sha256(b"").hexdigest(), "false"])

    def test_missing_file_and_directory_are_unreadable(self):
        self.assertEqual(self.invoke("hash", self.output / "missing.exe"), ["unreadable"])
        self.assertEqual(self.invoke("hash", self.output), ["unreadable"])

    def test_cancellation_stops_hashing(self):
        fixture = self.output / "cancel.exe"
        fixture.write_bytes(b"synthetic")
        self.assertEqual(self.invoke("cancel", fixture), ["cancelled"])


if __name__ == "__main__":
    unittest.main()
