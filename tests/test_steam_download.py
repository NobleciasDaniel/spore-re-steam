"""Acquisition guards; synthetic commands only, no account or game content."""
import errno
import json
import os
import pty
import select
import shutil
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

    def run_pty(self, *args, minimum='100000000', private=None, capture_stderr=False,
                account=None, expect_client=False, free_gib=None):
        """Only a fake client and explicitly fabricated account names are used."""
        with tempfile.TemporaryDirectory() as temp:
            sentinel = Path(temp) / 'client-ran'
            client = Path(temp) / 'fake-steamcmd'
            client.write_text('#!/bin/sh\nprintf \'%s\\n\' "$@" > "' + str(sentinel) + '"\n')
            client.chmod(0o700)
            env = dict(os.environ, SPORE_PRIVATE_ROOT=str(private or temp), STEAMCMD=str(client))
            env.pop('SPORE_STEAM_MIN_FREE_GIB', None)
            if minimum is not None:
                env['SPORE_STEAM_MIN_FREE_GIB'] = minimum
            if free_gib is not None:
                # Source-only fixture: deterministic free space, with the production guard unchanged.
                (Path(temp) / 'sitecustomize.py').write_text(
                    'import shutil\nfrom types import SimpleNamespace\n'
                    f'shutil.disk_usage = lambda path: SimpleNamespace(free={free_gib} * 1024**3)\n')
                env['PYTHONPATH'] = temp
            master, slave = pty.openpty()
            try:
                child = subprocess.Popen(['bash', str(SCRIPT), *args], env=env,
                                         stdin=slave, stdout=slave,
                                         stderr=subprocess.PIPE if capture_stderr else slave)
                if account is not None:
                    os.write(master, (account + '\n').encode())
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
                combined = output.decode() + (stderr or b'').decode()
                if expect_client:
                    self.assertTrue(sentinel.exists(), combined)
                    return child.returncode, combined, sentinel.read_text().splitlines()
                self.assertFalse(sentinel.exists(), 'Guard must run before SteamCMD')
                return child.returncode, combined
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

    def test_depot_download_rejects_unverified_pairs_and_extra_arguments(self):
        for args in [('17390', '17442'), ('17440', '17391'), ('24720', '17442'),
                     ('17440', '17442', 'unverified-manifest')]:
            with self.subTest(args=args):
                result = self.run_script('--download-depot', *args)
                self.assertNotEqual(result.returncode, 0)

    def test_depot_download_constructs_exact_pinned_command(self):
        if shutil.disk_usage(tempfile.gettempdir()).free < 1024**3:
            self.skipTest('Positive command test requires the 1 GiB free-space guard')
        with tempfile.TemporaryDirectory() as temp:
            # Spaces exercise argv boundaries without relying on shell concatenation.
            private = Path(temp) / 'private storage'
            code, output, args = self.run_pty('--download-depot', '17440', '17442',
                                            private=private, minimum='1',
                                            account='synthetic_fixture_account', expect_client=True)
            destination = private.resolve() / 'steam/depots/17440/17442/3892096300264012694'
            self.assertEqual(code, 0, output)
            self.assertEqual(args, [
                '+@sSteamCmdForcePlatformType', 'windows', '+@ShutdownOnFailedCommand', '1',
                '+login', 'synthetic_fixture_account', '+licenses_for_app', '17390',
                '+licenses_for_app', '17440', '+sDepotDownloadFileFilter', '',
                '+download_depot', '17440', '17442',
                '3892096300264012694', '0', str(destination), '+quit'])
            self.assertTrue(destination.is_dir())
            self.assertNotIn('+app_update', args)
            self.assertNotIn('+force_install_dir', args)

    def test_full_app_command_is_preserved(self):
        if shutil.disk_usage(tempfile.gettempdir()).free < 1024**3:
            self.skipTest('Positive command test requires the 1 GiB free-space guard')
        with tempfile.TemporaryDirectory() as temp:
            code, output, args = self.run_pty('--download', '24720', private=temp,
                                            minimum='1', account='synthetic_fixture_account',
                                            expect_client=True)
            destination = Path(temp).resolve() / 'steam/apps/24720'
            self.assertEqual(code, 0, output)
            self.assertEqual(args, [
                '+@sSteamCmdForcePlatformType', 'windows', '+@ShutdownOnFailedCommand', '1',
                '+force_install_dir', str(destination), '+login', 'synthetic_fixture_account',
                '+licenses_for_app', '17390', '+licenses_for_app', '24720',
                '+sDepotDownloadFileFilter', '', '+app_update', '24720', 'validate', '+quit'])

    def test_legacy_ga_constructs_exact_isolated_command(self):
        with tempfile.TemporaryDirectory() as temp:
            private = Path(temp) / 'private storage'
            original = private / 'steam/apps/24720/original-fixture'
            original.parent.mkdir(parents=True)
            original.write_text('unchanged synthetic original')
            original.parent.with_suffix('.inventory-sealed').write_text('synthetic seal')
            code, output, args = self.run_pty('--download-ga-legacy', private=private,
                                            minimum=None, free_gib=4,
                                            account='synthetic_fixture_account', expect_client=True)
            destination = private.resolve() / 'steam/depots/24720/24721/7407510787032991484'
            self.assertEqual(code, 0, output)
            self.assertEqual(args, [
                '+@sSteamCmdForcePlatformType', 'windows', '+@ShutdownOnFailedCommand', '1',
                '+login', 'synthetic_fixture_account', '+licenses_for_app', '17390',
                '+licenses_for_app', '24720', '+sDepotDownloadFileFilter', '*.exe',
                '+download_depot', '24720', '24721', '7407510787032991484', '0',
                str(destination), '+sDepotDownloadFileFilter', '', '+quit'])
            self.assertTrue(destination.is_dir())
            scope = json.loads(destination.with_suffix('.download-scope.json').read_text())
            self.assertEqual(scope['requested_filter'], '*.exe')
            self.assertEqual(scope['scope'], 'partial-executables-only')
            self.assertEqual(scope['manifest_id'], '7407510787032991484')
            self.assertFalse(scope['completion_verified'])
            self.assertEqual(original.read_text(), 'unchanged synthetic original')
            self.assertIn('unverified', output)
            scope_file = destination.with_suffix('.download-scope.json')
            before = scope_file.stat().st_mtime_ns
            code, output, resumed_args = self.run_pty('--download-ga-legacy', private=private,
                                                    minimum=None, free_gib=4,
                                                    account='synthetic_fixture_account', expect_client=True)
            self.assertEqual(code, 0, output)
            self.assertEqual(resumed_args, args)
            self.assertEqual(scope_file.stat().st_mtime_ns, before)

    def test_legacy_ga_preserves_mismatching_scope_record(self):
        with tempfile.TemporaryDirectory() as temp:
            scope = Path(temp) / 'steam/depots/24720/24721/7407510787032991484.download-scope.json'
            scope.parent.mkdir(parents=True)
            scope.write_text('{"scope": "different-fixture"}')
            code, output = self.run_pty('--download-ga-legacy', private=temp, minimum=None, free_gib=4)
            self.assertNotEqual(code, 0)
            self.assertIn('scope differs', output)
            self.assertEqual(scope.read_text(), '{"scope": "different-fixture"}')

    def test_legacy_ga_rejects_manifest_and_other_extra_arguments(self):
        for extra in [('7407510787032991484',), ('24720', '24721'),
                      ('--download', '24720'), ('not-a-password',)]:
            with self.subTest(extra=extra):
                result = self.run_script('--download-ga-legacy', *extra)
                self.assertEqual(result.returncode, 2)

    def test_legacy_ga_requires_four_gib_and_honors_higher_minimum(self):
        for minimum, free_gib, message in [
                (None, 3, 'need at least 4 GiB'),
                ('1', 100, 'requires a minimum of 4 GiB'),
                ('5', 4, 'need at least 5 GiB')]:
            with self.subTest(minimum=minimum):
                code, output = self.run_pty('--download-ga-legacy', minimum=minimum, free_gib=free_gib)
                self.assertNotEqual(code, 0)
                self.assertIn(message, output)

    def test_legacy_ga_destination_guards_prevent_client_launch(self):
        for kind in ('seal', 'dangling-seal', 'symlink', 'nested-link', 'scope-link', 'git'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temp:
                destination = Path(temp) / 'steam/depots/24720/24721/7407510787032991484'
                destination.parent.mkdir(parents=True)
                if kind == 'seal':
                    destination.with_suffix('.inventory-sealed').write_text('synthetic seal')
                elif kind == 'dangling-seal':
                    destination.with_suffix('.inventory-sealed').symlink_to(Path(temp) / 'missing')
                elif kind == 'symlink':
                    destination.symlink_to(ROOT, target_is_directory=True)
                elif kind == 'nested-link':
                    destination.mkdir()
                    (destination / 'DataEP1').symlink_to(ROOT, target_is_directory=True)
                elif kind == 'scope-link':
                    destination.with_suffix('.download-scope.json').symlink_to(ROOT / 'README.md')
                else:
                    (destination.parent / '.git').mkdir()
                code, output = self.run_pty('--download-ga-legacy', private=temp)
                self.assertNotEqual(code, 0)
                self.assertIn({'seal': 'inventoried and sealed', 'dangling-seal': 'inventoried and sealed',
                               'symlink': 'Symlink', 'nested-link': 'Symlink', 'scope-link': 'Symlink',
                               'git': 'Git checkout'}[kind], output)

    def test_sealed_depot_snapshot_prevents_client_launch(self):
        for symlink in (False, True):
            with self.subTest(symlink=symlink), tempfile.TemporaryDirectory() as temp:
                seal = Path(temp) / 'steam/depots/17440/17442/3892096300264012694.inventory-sealed'
                seal.parent.mkdir(parents=True)
                if symlink:
                    seal.symlink_to(Path(temp) / 'nonexistent')
                else:
                    seal.write_text('{"schema": 1, "report": "synthetic-report.json"}')
                code, output = self.run_pty('--download-depot', '17440', '17442', private=temp)
                self.assertNotEqual(code, 0)
                self.assertIn('inventoried and sealed', output)

    def test_depot_write_symlink_prevents_client_launch(self):
        with tempfile.TemporaryDirectory() as temp:
            link = Path(temp) / 'steam/depots'
            link.parent.mkdir(parents=True)
            link.symlink_to(ROOT, target_is_directory=True)
            code, output = self.run_pty('--download-depot', '17440', '17442', private=temp)
        self.assertNotEqual(code, 0)
        self.assertIn('Symlink in private write destination', output)

    def test_depot_git_ancestor_prevents_client_launch(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / 'steam/depots/.git').mkdir(parents=True)
            code, output = self.run_pty('--download-depot', '17440', '17442', private=temp)
        self.assertNotEqual(code, 0)
        self.assertIn('inside a Git checkout', output)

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
        for args in [('--session',), ('--download', '24720'),
                     ('--download-depot', '17440', '17442'), ('--download-ga-legacy',)]:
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
