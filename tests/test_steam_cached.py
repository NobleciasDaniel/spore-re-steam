"""Synthetic SteamCMD fixtures only; never access an installed client or auth files."""
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/download-steam-cached.py'
spec = importlib.util.spec_from_file_location('steam_cached', SCRIPT)
cached = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cached)


class CachedSteamTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.private = self.root / 'private with spaces'
        self.client = self.root / 'fake-client'
        self.client.write_text('#!/usr/bin/env python3\nimport sys\nprint("discard-private-client-output")\nsys.stderr.write("discard-private-client-error")\n')
        self.client.chmod(0o700)
        self.disk = mock.patch.object(cached.shutil, 'disk_usage', return_value=type('Usage', (), {'free': 2 * 1024**3})())
        self.disk.start()
        self.addCleanup(self.disk.stop)

    def destination(self, recipe='legacy-dlls'):
        app, depot, manifest, _, prefix = cached.RECIPES[recipe]
        return self.private / prefix / 'steam/depots' / app / depot / manifest

    def run_fake(self, recipe='legacy-dlls', timeout=10):
        return cached.run(recipe, 'fixture_account', self.private, self.client, timeout)

    def test_fixed_argv_prompt_guards_and_filter_clear(self):
        self.assertEqual(cached.RECIPES, {
            'legacy-dlls': ('24720', '24721', '7407510787032991484', '*.dll', 'steam-legacy-runtime-snapshot'),
            'creepy-cute': ('17440', '17442', '3892096300264012694', '', ''),
        })
        for recipe in cached.RECIPES:
            args = cached.command(self.client, 'fixture_account', recipe, self.destination(recipe))
            login = args.index('+login')
            self.assertLess(args.index('+@NoPromptForPassword'), login)
            self.assertLess(args.index('+@ShutdownOnFailedCommand'), login)
            self.assertEqual(args[-3:], ['+sDepotDownloadFileFilter', '', '+quit'])
            app, depot, manifest, file_filter, _ = cached.RECIPES[recipe]
            start = args.index('+download_depot')
            self.assertEqual(args[start:start+6], ['+download_depot', app, depot, manifest, '0', str(self.destination(recipe))])
            self.assertEqual(args[args.index('+sDepotDownloadFileFilter')+1], file_filter)
            self.assertEqual(args[login+1:login+3], ['fixture_account', '+sDepotDownloadFileFilter'])

    def test_devnull_new_session_and_receipt_without_account(self):
        real_popen = subprocess.Popen
        with mock.patch.object(cached.subprocess, 'Popen', wraps=real_popen) as popen:
            self.assertEqual(self.run_fake(), 0)
        kwargs = popen.call_args.kwargs
        for stream in ('stdin', 'stdout', 'stderr'):
            self.assertEqual(kwargs[stream], subprocess.DEVNULL)
        self.assertTrue(kwargs['start_new_session'])
        receipt = self.destination().with_suffix('.acquisition-result.json')
        text = receipt.read_text()
        report = json.loads(text)
        self.assertNotIn('fixture_account', text)
        self.assertTrue(report['client_completed'])
        self.assertFalse(report['completion_verified'])
        self.assertTrue(report['inventory_required'])
        self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.destination().iterdir()), [])
        with self.assertRaises(ValueError):
            self.run_fake()

    def test_sealed_missing_destination_and_existing_original_rejected(self):
        for sealed in (True, False):
            dest = self.destination()
            dest.parent.mkdir(parents=True, exist_ok=True)
            if sealed:
                marker = dest.with_suffix('.inventory-sealed')
                marker.symlink_to(self.root / 'missing')
            else:
                dest.mkdir()
            with mock.patch.object(cached.subprocess, 'Popen') as popen:
                with self.assertRaises(ValueError):
                    self.run_fake()
                popen.assert_not_called()
            if sealed:
                marker.unlink()

    def test_git_and_symlink_destinations_rejected(self):
        self.private.mkdir()
        (self.private / '.git').write_text('gitdir: elsewhere')
        with self.assertRaises(ValueError):
            self.run_fake()
        (self.private / '.git').unlink()
        (self.private / 'steam-legacy-runtime-snapshot').symlink_to(self.root / 'elsewhere')
        with self.assertRaises(ValueError):
            self.run_fake()
        with self.assertRaises(ValueError):
            cached.checked_path(ROOT / 'private')

    def test_low_disk_and_invalid_account_do_not_launch(self):
        with mock.patch.object(cached.subprocess, 'Popen') as popen:
            for account in ('', 'anonymous', 'name +quit', 'name\npassword'):
                with self.assertRaises(ValueError):
                    cached.run('legacy-dlls', account, self.private, self.client, 10)
            cached.shutil.disk_usage.return_value.free = 1024**3 - 1
            with self.assertRaises(ValueError):
                self.run_fake()
            popen.assert_not_called()

    def test_failure_is_not_completion(self):
        self.client.write_text('#!/bin/sh\nexit 7\n')
        self.assertEqual(self.run_fake('creepy-cute'), 1)
        report = json.loads(self.destination('creepy-cute').with_suffix('.acquisition-result.json').read_text())
        self.assertEqual(report['exit_code'], 7)
        self.assertFalse(report['client_completed'])
        self.assertFalse(report['completion_verified'])

    def test_timeout_stops_own_child_group_and_keeps_unrelated_process(self):
        pid_file = self.root / 'child.pid'
        self.client.write_text('#!/usr/bin/env python3\nimport os, signal, time\n'
                               'pid = os.fork()\n'
                               'if pid == 0:\n signal.signal(signal.SIGTERM, signal.SIG_IGN)\n while True: time.sleep(1)\n'
                               f'open({str(pid_file)!r}, "w").write(str(pid))\n'
                               'while True: time.sleep(1)\n')
        unrelated = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])
        try:
            self.assertEqual(self.run_fake(timeout=1), 1)
            self.assertIsNone(unrelated.poll())
            pid = int(pid_file.read_text())
            for _ in range(30):
                state = subprocess.run(['ps', '-o', 'stat=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
                if not state or state.startswith('Z'):
                    break
                time.sleep(.05)
            self.assertTrue(not state or state.startswith('Z'), state)
            report = json.loads(self.destination().with_suffix('.acquisition-result.json').read_text())
            self.assertTrue(report['timed_out'])
            self.assertFalse(report['client_completed'])
        finally:
            unrelated.terminate()
            unrelated.wait()

    def test_exited_launcher_cannot_leave_running_children(self):
        pid_file = self.root / 'orphan.pid'
        self.client.write_text('#!/usr/bin/env python3\nimport os, signal, time\n'
                               'pid = os.fork()\n'
                               'if pid == 0:\n while True: time.sleep(1)\n'
                               f'open({str(pid_file)!r}, "w").write(str(pid))\n')
        self.assertEqual(self.run_fake(), 0)
        pid = int(pid_file.read_text())
        for _ in range(30):
            state = subprocess.run(['ps', '-o', 'stat=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
            if not state or state.startswith('Z'):
                break
            time.sleep(.05)
        self.assertTrue(not state or state.startswith('Z'), state)

    def test_secret_arguments_not_supported_or_echoed(self):
        result = subprocess.run([sys.executable, str(SCRIPT), 'legacy-dlls', '--account', 'fixture_account',
                                 '--password', 'synthetic-secret'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn('synthetic-secret', result.stdout + result.stderr)
        self.assertNotIn('fixture_account', result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
