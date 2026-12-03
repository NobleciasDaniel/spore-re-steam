"""Synthetic identity/provenance tests; never execute Steam or proprietary code."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/analyze-steam-legacy.py"
spec = importlib.util.spec_from_file_location("legacy_analysis", SCRIPT)
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


class LegacyAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.private = Path(self.temp.name).resolve()
        self.image = self.private / "synthetic.exe"
        self.image.write_bytes(b"synthetic fixture, not a PE or a game")
        self.csv = self.private / "functions.csv"
        self.csv.write_text("address,size,thunk,name\n00401000,6,false,fixture\n")
        self.receipt = self.private / "validation.json"
        self.evidence = {
            "schema": "sporere-ghidra-analysis-v1",
            "image_sha256": analysis.managed.digest(self.image),
            "functions_csv_sha256": analysis.managed.digest(self.csv),
            "exporter_sha256": analysis.managed.digest(ROOT / "tools/ghidra/ExportFunctions.java"),
            "ghidra_version": "synthetic-fixture", "analysis_completed": True,
            "body_extent_audit_completed": True}
        self.write_receipt()
        self.output = self.private / "output"
        patch = mock.patch.object(analysis, "EXPECTED_SHA256", self.evidence["image_sha256"])
        patch.start()
        self.addCleanup(patch.stop)
        env = mock.patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def write_receipt(self):
        self.receipt.write_text(json.dumps(self.evidence))

    def generate(self):
        return analysis.generate(self.output, self.image, self.csv, self.receipt)

    def check(self):
        return analysis.check(self.output, self.image, self.csv, self.receipt)

    def fake_recompiler(self, command, **kwargs):
        self.assertEqual(command[command.index("--config") + 1], str(analysis.CONFIG))
        for flag in ("--no-native", "--no-fold-rodata"):
            self.assertIn(flag, command)
        self.assertEqual(kwargs["env"]["SPORERE_ANALYSIS_EXE"], str(self.image))
        extra = Path(kwargs["env"]["SPORERE_ANALYSIS_EXTRA"])
        self.assertEqual(analysis.managed.extra_entries(extra), set())
        out = Path(command[command.index("--out") + 1])
        (out / "table.c").write_text(
            "const struct { unsigned va; void* fn; } g_recomp_table[] = {{0x00401000u, f_00401000}};\n")
        (out / "part_0000.c").write_text("void f_00401000(void *ctx) {}\n")
        return subprocess.CompletedProcess(command, 0)

    def test_analysis_output_is_verified_but_rejected_by_normal_builder(self):
        with mock.patch.object(analysis.subprocess, "run", side_effect=self.fake_recompiler):
            self.assertFalse(self.generate()["runnable"])
        self.assertFalse(self.check()["runnable"])
        self.assertFalse((self.output / "provenance.json").exists())
        with self.assertRaisesRegex(ValueError, "Missing managed provenance"):
            analysis.managed.check(self.output)
        # Renaming the analysis receipt cannot masquerade as supported-build provenance either.
        (self.output / "provenance.json").write_text((self.output / analysis.PROVENANCE).read_text())
        with self.assertRaisesRegex(ValueError, "Unsupported provenance schema"):
            analysis.managed.check(self.output)

    def test_wrong_image_and_unbound_metadata_prevent_generator_launch(self):
        for key, value in [("image_sha256", "0" * 64), ("functions_csv_sha256", "0" * 64),
                           ("exporter_sha256", "0" * 64), ("schema", "unreviewed"),
                           ("analysis_completed", False), ("body_extent_audit_completed", False),
                           ("ghidra_version", "")]:
            with self.subTest(key=key):
                original = self.evidence[key]
                self.evidence[key] = value
                self.write_receipt()
                with mock.patch.object(analysis.subprocess, "run") as run:
                    with self.assertRaises(ValueError):
                        self.generate()
                    run.assert_not_called()
                self.evidence[key] = original
        self.write_receipt()
        self.image.write_bytes(b"different fixture")
        with self.assertRaisesRegex(ValueError, "Wrong executable"):
            self.generate()

    def test_modified_inputs_or_outputs_fail_analysis_check(self):
        with mock.patch.object(analysis.subprocess, "run", side_effect=self.fake_recompiler):
            self.generate()
        part = self.output / "part_0000.c"
        original = part.read_text()
        part.write_text(original + "/* changed */")
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.check()
        part.write_text(original)
        self.evidence["ghidra_version"] = "different-receipt"
        self.write_receipt()
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.check()

    def test_input_change_during_generation_does_not_publish(self):
        def change(command, **kwargs):
            result = self.fake_recompiler(command, **kwargs)
            self.csv.write_text(self.csv.read_text() + "00401010,1,false,new_fixture\n")
            return result
        with mock.patch.object(analysis.subprocess, "run", side_effect=change):
            with self.assertRaisesRegex(ValueError, "identity"):
                self.generate()
        self.assertFalse(self.output.exists())

    def test_modified_analysis_contract_is_rejected(self):
        with mock.patch.object(analysis.subprocess, "run", side_effect=self.fake_recompiler):
            self.generate()
        path = self.output / analysis.PROVENANCE
        original = json.loads(path.read_text())
        for key, value in (("flags", []), ("supplementary_entries", "unreviewed"),
                           ("coverage_verified", True), ("authentication_verified", True)):
            with self.subTest(key=key):
                record = dict(original, **{key: value})
                path.write_text(json.dumps(record))
                with self.assertRaisesRegex(ValueError, "analysis-only contract"):
                    self.check()

    def test_private_output_and_existing_files_are_preserved(self):
        self.output.mkdir()
        original = self.output / "keep"
        original.write_text("unchanged")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.generate()
        self.assertEqual(original.read_text(), "unchanged")
        self.output = self.private / "checkout/output"
        self.output.parent.mkdir()
        (self.output.parent / ".git").symlink_to(self.private / "missing-git")
        with self.assertRaisesRegex(ValueError, "Git"):
            self.generate()

    def test_profile_and_extra_entry_overrides_are_rejected(self):
        for name in ("RECOMP_CONFIG", "SPORERE_EXTRA_FUNCTIONS"):
            with self.subTest(name=name), mock.patch.dict(os.environ, {name: "unreviewed"}):
                with self.assertRaisesRegex(ValueError, "overrides"):
                    self.generate()

    def test_sealed_snapshot_is_readable_but_never_an_output_destination(self):
        for symlink in (False, True):
            with self.subTest(symlink=symlink):
                snapshot = self.private / ("snapshot-link" if symlink else "snapshot")
                snapshot.mkdir()
                seal = snapshot.with_suffix(".inventory-sealed")
                if symlink:
                    seal.symlink_to(self.private / "nonexistent-report")
                else:
                    seal.write_text("synthetic inventory marker")
                self.assertEqual(analysis.private_path(snapshot), snapshot)
                self.output = snapshot / "SporebinEP1/analysis"
                with mock.patch.object(analysis.subprocess, "run") as run:
                    with self.assertRaisesRegex(ValueError, "inventoried and sealed"):
                        self.generate()
                    run.assert_not_called()
                self.assertFalse(self.output.exists())

    def test_real_analysis_config_rejects_synthetic_image(self):
        env = dict(os.environ, SPORERE_ANALYSIS_EXE=str(self.image),
                   SPORERE_ANALYSIS_CSV=str(self.csv), SPORERE_ANALYSIS_EXTRA=str(self.private / "extra"))
        result = subprocess.run([sys.executable, "-I", str(analysis.CONFIG)], env=env,
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exact historical Steam GA", result.stderr)


if __name__ == "__main__":
    unittest.main()
