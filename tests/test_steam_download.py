"""Acquisition guards; synthetic commands only, no account or game content."""
import errno
import os
import pty
import select
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/download-steam.sh'


class SteamDownloadTests(unittest.TestCase):
    def run_script(self, *args, private=None, client=None):
        env = os.environ.copy()
        with tempfile.TemporaryDirectory() as temp:
            env['SPORE_PRIVATE_ROOT'] = str(private or temp)
            env['STEAMCMD'] = str(client or Path(temp) / 'missing-client')
            return subprocess.run(['bash', str(SCRIPT), *args], env=env,
                                  text=True, capture_output=True)

    def run_pty(self, *args, minimum='100000000', private=None, capture_stderr=False):
        """A synthetic client only; no Steam account input is ever supplied."""
        with tempfile.TemporaryDirectory() as temp:
            sentinel = Path(temp) / 'client-ran'
            client = Path(temp) / 'fake-steamcmd'
            client.write_text('#!/bin/sh\nprintf ran > "' + str(sentinel) + '"\n')
            client.chmod(0o700)
            env = dict(os.environ, SPORE_PRIVATE_ROOT=str(private or temp),
                       STEAMCMD=str(client), SPORE_STEAM_MIN_FREE_GIB=minimum)
            master, slave = pty.openpty()
            try:
                child = subprocess.Popen(['bash', str(SCRIPT), *args], env=env,
                                         stdin=slave, stdout=slave,
                                         stderr=subprocess.PIPE if capture_stderr else slave)
                try:
                    _, stderr = child.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.communicate()
                    self.fail('Guard did not terminate before interactive input')
                output = bytearray()
                while select.select([master], [], [], 0.1)[0]:
                    try:
                        part = os.read(master, 4096)
                    except OSError as exc:
                        if exc.errno == errno.EIO:
                            break
                        raise
                    if not part:
                        break
                    output.extend(part)
                self.assertFalse(sentinel.exists(), 'Guard must run before SteamCMD')
                return child.returncode, output.decode() + (stderr or b'').decode()
            finally:
                if slave is not None:
                    os.close(slave)
                os.close(master)

    def test_high_disk_threshold_prevents_client_launch(self):
        code, output = self.run_pty('--download', '24720')
        self.assertNotEqual(code, 0)
        self.assertIn('need at least 100000000 GiB', output)

    def test_invalid_minimum_prevents_client_launch(self):
        for minimum in ('invalid', '-1', '0'):
            with self.subTest(minimum=minimum):
                code, output = self.run_pty('--download', '24720', minimum=minimum)
                self.assertNotEqual(code, 0)
                self.assertIn('positive', output)

    def test_captured_stderr_prevents_client_launch(self):
        code, output = self.run_pty('--session', capture_stderr=True)
        self.assertNotEqual(code, 0)
        self.assertIn('interactive Terminal', output)

    def test_rejects_child_write_symlinks(self):
        for relative in ('downloads', 'reports', 'steam', 'steam/apps'):
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as temp:
                linked = Path(temp) / relative
                linked.parent.mkdir(parents=True, exist_ok=True)
                linked.symlink_to(ROOT, target_is_directory=True)
                result = self.run_script('--metadata', private=temp, client='/usr/bin/true')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Symlink', result.stderr)

    def test_rejects_client_resolving_into_repo(self):
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'fake-client'
            client.symlink_to(SCRIPT)
            result = self.run_script('--metadata', client=client)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('SteamCMD must be outside', result.stderr)

    def test_rejects_link_in_selected_app_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            app = Path(temp) / 'steam/apps/24720'
            app.mkdir(parents=True)
            (app / 'Data').symlink_to(ROOT, target_is_directory=True)
            code, output = self.run_pty('--download', '24720', private=temp)
        self.assertNotEqual(code, 0)
        self.assertIn('Symlink in mutable', output)

    @unittest.skipUnless(os.uname().sysname == 'Darwin', 'macOS bootstrap only')
    def test_rejects_bootstrap_file_symlinks_before_network(self):
        for relative in ('downloads/steamcmd_osx.tar.gz.part',
                         'downloads/steamcmd_osx.tar.gz',
                         'downloads/steamcmd-macos/steamcmd.sh'):
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as temp:
                linked = Path(temp) / relative
                linked.parent.mkdir(parents=True)
                linked.symlink_to(ROOT / 'README.md')
                result = self.run_script('--bootstrap', private=temp)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Symlink', result.stderr)

    def test_sealed_originals_prevent_client_launch(self):
        for symlink in (False, True):
            with self.subTest(symlink=symlink), tempfile.TemporaryDirectory() as temp:
                seal = Path(temp) / 'steam/apps/24720.inventory-sealed'
                seal.parent.mkdir(parents=True)
                if symlink:
                    seal.symlink_to(Path(temp) / 'nonexistent-report')
                else:
                    seal.write_text('{"schema": 1, "report": "synthetic-report.json"}')
                code, output = self.run_pty('--download', '24720', private=temp)
                self.assertNotEqual(code, 0)
                self.assertIn('inventoried and sealed', output)

    def test_private_storage_in_other_git_checkout_is_rejected(self):
        for git_directory in (True, False):
            with self.subTest(git_directory=git_directory), tempfile.TemporaryDirectory() as temp:
                git = Path(temp) / '.git'
                if git_directory:
                    git.mkdir()
                else:
                    git.write_text('gitdir: /synthetic/worktree')
                result = self.run_script('--metadata', private=Path(temp) / 'private')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('outside every Git checkout', result.stderr)
                self.assertFalse((Path(temp) / 'private').exists())

    def test_client_in_other_git_checkout_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / '.git').mkdir()
            client = Path(temp) / 'steamcmd'
            client.write_text('#!/bin/sh\nexit 0\n')
            client.chmod(0o700)
            result = self.run_script('--metadata', client=client)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside every Git checkout', result.stderr)

    def test_help_needs_no_client(self):
        result = self.run_script('--help')
        self.assertEqual(result.returncode, 0)
        self.assertIn('Steam Guard', result.stdout)

    def test_rejects_unknown_app(self):
        result = self.run_script('--download', '999')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Unsupported app ID', result.stderr)

    def test_rejects_extra_password_argument(self):
        result = self.run_script('--download', '17390', 'not-a-password')
        self.assertNotEqual(result.returncode, 0)

    def test_rejects_private_storage_in_repo(self):
        result = self.run_script('--metadata', private=ROOT / 'game-files')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside', result.stderr)
        self.assertFalse((ROOT / 'game-files').exists())

    def test_rejects_symlink_into_repo(self):
        with tempfile.TemporaryDirectory() as temp:
            linked = Path(temp) / 'linked'
            linked.symlink_to(ROOT, target_is_directory=True)
            result = self.run_script('--metadata', private=linked / 'game-files')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside', result.stderr)

    def test_authenticated_modes_reject_output_capture(self):
        for args in [('--session',), ('--download', '24720')]:
            with self.subTest(args=args):
                result = self.run_script(*args, client='/usr/bin/true')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('interactive Terminal', result.stderr)

    def test_missing_client_is_actionable(self):
        result = self.run_script('--metadata')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('--bootstrap', result.stderr)


if __name__ == '__main__':
    unittest.main()
