"""Synthetic fixtures only: no test represents a supported real game executable."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("recompile_game", REPO / "scripts/recompile-game.py")
recompile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recompile)


class RecompileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.exe = self.root / "fixture.exe"
        self.exe.write_bytes(b"synthetic-only executable")
        self.csv = self.root / "functions.csv"
        self.csv.write_text("address,size,thunk,name\n00401000,12,false,fixture\n")
        self.extra = self.root / "manual-extra.txt"
        self.extra.write_text("# manual fixture\n00402000\n")
        self.out = self.root / "generated"
        self.config = {"IMAGE": str(self.exe), "FUNCTIONS_CSV": str(self.csv),
                       "EXTRA_FUNCTIONS": str(self.extra)}
        self.guard = patch.object(recompile.runpy, "run_path", return_value=self.config)
        self.guard.start()
        self.addCleanup(self.guard.stop)
        self.commands = []

    def fake_run(self, command, **kwargs):
        self.commands.append((command, kwargs["env"]))
        extras = Path(kwargs["env"]["SPORERE_EXTRA_FUNCTIONS"])
        self.assertNotEqual(extras, self.extra)
        self.assertEqual(kwargs["env"]["RECOMP_CONFIG"], str(recompile.CONFIG))
        if command[2] == str(recompile.SUPPLEMENT):
            extras.write_text("# generated fixture\n00403000\n")
        else:
            self.assertEqual(command[3:9], ["--config", str(recompile.CONFIG), "--functions", "all", "--split", "400"])
            output = Path(command[-1])
            (output / "part_0000.c").write_text("void f_00401000(Ctx* c) {}\n")
            (output / "table.c").write_text(
                "const Entry g_recomp_table[] = {\n    {0x00401000u, f_00401000},\n};\n")
        return subprocess.CompletedProcess(command, 0)

    def generate(self):
        with patch.object(recompile.subprocess, "run", side_effect=self.fake_run):
            return recompile.generate(self.out)

    def test_synthetic_generation_preserves_inputs_and_checks(self):
        before = self.extra.read_bytes()
        with patch.dict(os.environ, {"RECOMP_CONFIG": "/ignored/override.py"}):
            result = self.generate()
        self.assertFalse(result["runtime_verified"])
        self.assertEqual(self.extra.read_bytes(), before)
        self.assertEqual(recompile.extra_entries(self.out / "extra_functions.txt"), {0x402000, 0x403000})
        self.assertEqual(recompile.check(self.out)["provenance"], "verified")
        self.assertEqual(len(self.commands), 2)
        record = json.loads((self.out / recompile.PROVENANCE).read_text())
        self.assertIn("tools/recomp/game.py", record["inputs"]["sources"])
        self.assertIn("third_party/x86recomp/tools/recomp.py", record["inputs"]["sources"])
        self.assertIn("table.c", record["outputs"])

    def test_missing_modified_or_added_outputs_rejected(self):
        self.generate()
        table = self.out / "table.c"
        original = table.read_bytes()
        table.write_bytes(original + b"// changed\n")
        with self.assertRaisesRegex(ValueError, "outputs"):
            recompile.check(self.out)
        table.write_bytes(original)
        added = self.out / "unexpected.c"
        added.write_text("unexpected")
        with self.assertRaisesRegex(ValueError, "outputs"):
            recompile.check(self.out)
        added.unlink()
        (self.out / "part_0000.c").unlink()
        with self.assertRaisesRegex(ValueError, "Missing or empty"):
            recompile.check(self.out)

    def test_empty_table_rejected_even_with_matching_hash(self):
        self.generate()
        table = self.out / "table.c"
        table.write_text("const Entry g_recomp_table[] = {};\n")
        manifest = self.out / recompile.PROVENANCE
        record = json.loads(manifest.read_text())
        record["outputs"]["table.c"] = {"size": table.stat().st_size, "sha256": recompile.digest(table)}
        manifest.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, "Empty or invalid"):
            recompile.check(self.out)

    def test_changed_inputs_rejected(self):
        self.generate()
        for path in (self.exe, self.csv, self.extra):
            original = path.read_bytes()
            # Keep CSV syntax and count valid while changing a function's name.
            path.write_bytes(original.replace(b"fixture", b"renamed") if path == self.csv else original + b"\n")
            with self.assertRaisesRegex(ValueError, "Stale generated"):
                recompile.check(self.out)
            path.write_bytes(original)

    def test_changed_generator_set_rejected(self):
        self.generate()
        with patch.object(recompile, "source_paths", return_value=[recompile.CONFIG]):
            with self.assertRaisesRegex(ValueError, "generator sources"):
                recompile.check(self.out)

    def test_missing_provenance_or_input_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing managed"):
            recompile.check(self.out)
        self.generate()
        self.csv.unlink()
        with self.assertRaises(OSError):
            recompile.check(self.out)

    def test_csv_rejects_three_columns_invalid_thunk_duplicate_empty(self):
        rows = ["address,size,thunk\n00401000,12,false\n",
                "address,size,thunk,name\n00401000,12,FALSE,name\n",
                "address,size,thunk,name\n00401000,12, false,name\n",
                "address,size,thunk,name\n00401000,12,false,name\n00401000,8,true,other\n",
                "address,size,thunk,name\n",
                "address,size,thunk,name\n00401000,0,false,name\n"]
        for text in rows:
            with self.subTest(text=text):
                self.csv.write_text(text)
                with self.assertRaises(ValueError):
                    recompile.generate(self.out)
                self.assertFalse(self.out.exists())

    def test_private_output_and_no_overwrite(self):
        with self.assertRaisesRegex(ValueError, "absolute"):
            recompile.generate("relative")
        repo = self.root / "other-repo"
        repo.mkdir()
        (repo / ".git").write_text("gitdir: elsewhere")
        with self.assertRaisesRegex(ValueError, "outside every Git"):
            recompile.generate(repo / "output")
        self.generate()
        manifest = (self.out / recompile.PROVENANCE).read_bytes()
        with self.assertRaisesRegex(ValueError, "already exists"):
            recompile.generate(self.out)
        self.assertEqual(manifest, (self.out / recompile.PROVENANCE).read_bytes())

    def test_input_change_during_generation_not_published(self):
        original = recompile.input_state()
        changed = {**original, "function_count": 2}
        with patch.object(recompile, "input_state", side_effect=[original, changed]), \
                patch.object(recompile.subprocess, "run", side_effect=self.fake_run):
            with self.assertRaisesRegex(ValueError, "Inputs changed"):
                recompile.generate(self.out)
        self.assertFalse(self.out.exists())

    def test_subprocess_failure_keeps_private_logs_only(self):
        with patch.object(recompile.subprocess, "run", side_effect=subprocess.CalledProcessError(1, ["fixture"])):
            with self.assertRaisesRegex(ValueError, "private diagnostics"):
                recompile.generate(self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual(len(list(self.root.glob(".recompile-*-failed/data_entries.log"))), 1)

    def test_actual_cli_guard_rejects_synthetic_executable(self):
        # Separate process uses the real default profile, not the mocked config above.
        env = {**os.environ, "SPORERE_EXE": str(self.exe), "SPORERE_FUNCTIONS_CSV": str(self.csv)}
        run = subprocess.run([sys.executable, str(REPO / "scripts/recompile-game.py"),
                              "--output", str(self.out)], env=env, text=True, capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn("Unsupported executable SHA-256", run.stderr)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
