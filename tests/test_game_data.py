import hashlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("game_data", ROOT / "scripts/game_data.py")
game = importlib.util.module_from_spec(spec)
spec.loader.exec_module(game)


class GameDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "game with spaces"
        self.root.mkdir()

    def fixture(self):
        for name in ("Data", "DataEP1", "SporebinEP1"):
            (self.root / name).mkdir(exist_ok=True)
        (self.root / "Data/test.package").write_bytes(b"synthetic asset")
        for relative in game.REQUIRED_ASSETS:
            (self.root / relative).write_bytes(b"synthetic required asset")
        (self.root / "SporebinEP1/SporeApp.exe").write_bytes(b"synthetic executable")
        return [{"id": "synthetic-only", "sha256": hashlib.sha256(b"synthetic executable").hexdigest()}]

    def test_inventory_hash_and_unknown_edition(self):
        self.fixture()
        report = game.inspect(self.root)
        self.assertEqual(len(report["files"]), 6)
        self.assertIsNone(report["executables"][0]["profile"])
        self.assertFalse(report["ownership_verified"])
        entry = next(f for f in report["files"] if f["path"] == "Data/test.package")
        self.assertEqual(entry["sha256"], hashlib.sha256(b"synthetic asset").hexdigest())

    def test_unknown_executable_rejected_before_staging(self):
        self.fixture()
        dest = self.root.parent / "stage"
        with self.assertRaisesRegex(ValueError, "Unsupported executable"):
            game.prepare([self.root], dest)
        self.assertFalse(dest.exists())

    def test_observed_steam_identity_is_not_a_supported_profile(self):
        profiles = self.fixture()
        observed = [{**profiles[0], "id": "steam-synthetic", "version": "test", "status": "unsupported"}]
        with patch.object(game, "OBSERVED", observed):
            exe = game.inspect(self.root)["executables"][0]
            self.assertEqual(exe["edition"], "steam-synthetic")
            self.assertIsNone(exe["profile"])
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                game.verify(self.root)

    def test_historical_steam_hash_is_identified_but_cannot_be_staged(self):
        self.fixture()
        # Only the hash result is simulated; no proprietary executable is a test fixture.
        digest = "99e5de9e5891421e518526080671844775198e0b6b125e8b71d54df821ce03c1"
        actual_hash = game.sha256
        def fixture_hash(path):
            return digest if path.name == "SporeApp.exe" else actual_hash(path)
        dest = self.root.parent / "historical-stage"
        with patch.object(game, "sha256", side_effect=fixture_hash):
            report = game.inspect(self.root)
            exe = report["executables"][0]
            self.assertEqual(exe["edition"], "steam-ga-3.1.0.22")
            self.assertEqual(exe["version"], "3.1.0.22")
            self.assertEqual(exe["status"], "unsupported-runtime-integration-pending")
            self.assertIsNone(exe["profile"])
            self.assertFalse(report["ownership_verified"])
            self.assertEqual(report["runtime_compatibility"], "unverified")
            with self.assertRaisesRegex(ValueError, "Unsupported executable SHA-256 " + digest):
                game.verify(self.root)
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                game.prepare([self.root], dest)
        self.assertFalse(dest.exists())

    def test_missing_game(self):
        with self.assertRaisesRegex(ValueError, "Missing required"):
            game.verify(self.root)

    def test_private_outputs_cannot_enter_repository(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            game.write_json(ROOT / "private-report.json", {})

    def test_inventory_refuses_symlink_escape(self):
        (self.root / "external").symlink_to(self.root.parent)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            game.inspect(self.root)

    def test_report_cannot_overwrite_evidence(self):
        report = self.root.parent / "report.json"
        game.write_json(report, {"original": True})
        with self.assertRaises(FileExistsError):
            game.write_json(report, {})
        self.assertTrue(json.loads(report.read_text())["original"])
        self.assertEqual(report.stat().st_mode & 0o777, 0o600)

    def test_prepare_preserves_original_and_rejects_existing_dest(self):
        profiles = self.fixture()
        dest = self.root.parent / "stage"
        before = game.inspect(self.root)
        with patch.object(game, "PROFILES", profiles):
            result = game.prepare([self.root], dest)
            self.assertFalse(result["runtime_verified"])
            self.assertTrue((dest / "Data").is_symlink())
            self.assertEqual(game.verify(dest)["id"], "synthetic-only")
            with self.assertRaisesRegex(ValueError, "already exists"):
                game.prepare([self.root], dest)
        self.assertEqual(before, game.inspect(self.root))

    def test_separate_app_layout_and_collision(self):
        profiles = self.fixture()
        base = self.root.parent / "base"
        base.mkdir()
        (self.root / "Data").rename(base / "Data")
        with patch.object(game, "PROFILES", profiles):
            game.prepare([base, self.root], self.root.parent / "stage")
            (self.root / "Data").mkdir()
            with self.assertRaisesRegex(ValueError, "Ambiguous"):
                game.prepare([base, self.root], self.root.parent / "stage2")

    def test_manifest_redacts_account_and_discovers_expansion(self):
        apps = self.root / "steamapps"
        apps.mkdir()
        (apps / "appmanifest_24720.acf").write_text('''"AppState" {
          "appid" "24720" "name" "Spore GA" "buildid" "123" "installdir" "Spore GA"
          "LastOwner" "secret-owner" "InstalledDepots" { "24721" { "manifest" "456" } }
        }''')
        result = game.discover([self.root])
        self.assertEqual(result[0]["InstalledDepots"]["24721"]["manifest"], "456")
        self.assertNotIn("secret-owner", json.dumps(result))
        self.assertFalse(result[0]["ownership_verified"])

    def test_malformed_manifest_rejected(self):
        for text in ('"x" { "a" "b"', '"x" }', '}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                game.vdf_parse(text)

    def test_prepare_rejects_destination_inside_original(self):
        self.fixture()
        with self.assertRaisesRegex(ValueError, "separate"):
            game.prepare([self.root], self.root / "stage")

    def test_truncated_pe_safe(self):
        exe = self.root / "SporeApp.exe"
        exe.write_bytes(b"MZ" + b"\xff" * 62)
        self.assertEqual(game.pe_info(exe)["format"], "invalid-pe")

    def test_empty_archive_rejected(self):
        profiles = self.fixture()
        (self.root / game.REQUIRED_ASSETS[0]).write_bytes(b"")
        with patch.object(game, "PROFILES", profiles), self.assertRaisesRegex(ValueError, "empty required"):
            game.prepare([self.root], self.root.parent / "stage")

    def test_client_auth_files_are_not_opened(self):
        (self.root / "loginusers.vdf").write_text("must not be read")
        with patch.object(game, "sha256", side_effect=AssertionError("file was opened")):
            with self.assertRaisesRegex(ValueError, "authentication"):
                game.inspect(self.root)

    def test_other_git_repository_rejected(self):
        (self.root / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "every Git"):
            game.write_json(self.root / "report.json", {})

    def test_absolute_manifest_install_directory_rejected(self):
        apps = self.root / "steamapps"
        apps.mkdir()
        (apps / "appmanifest_24720.acf").write_text('"AppState" { "appid" "24720" "installdir" "/" }')
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            game.discover([self.root])

    def test_managed_inventory_seals_without_changing_game(self):
        managed = self.root / "steam/apps/24720"
        managed.mkdir(parents=True)
        (managed / "asset.package").write_bytes(b"fixture")
        before = game.inspect(managed)
        report = self.root / "reports/inventory.json"
        game.write_json(report, before)
        with patch.dict(os.environ, {"SPORE_PRIVATE_ROOT": str(self.root)}):
            game.seal_acquisition(managed, report)
        self.assertTrue(managed.with_name("24720.inventory-sealed").is_file())
        self.assertEqual(before, game.inspect(managed))

    def test_native_wrapper_rejects_make_output_override(self):
        result = subprocess.run(["bash", str(ROOT / "scripts/build-native.sh"), "OUT=" + str(ROOT)],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_managed_depot_inventory_creates_sibling_seal(self):
        depot = self.root / "steam/depots/17440/17442/123"
        depot.mkdir(parents=True)
        report = self.root / "reports/depot.json"
        game.write_json(report, {})
        with patch.dict(os.environ, {"SPORE_PRIVATE_ROOT": str(self.root)}):
            game.seal_acquisition(depot, report)
        self.assertTrue(depot.with_name("123.inventory-sealed").is_file())

    def test_packager_rejects_repo_output_before_build(self):
        result = subprocess.run(["bash", str(ROOT / "scripts/package-apk.sh")], text=True,
                                capture_output=True, env={**os.environ, "SPORE_PRIVATE_ROOT": str(self.root), "APK_OUT": str(ROOT)})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("outside", result.stderr)


if __name__ == "__main__":
    unittest.main()
