"""Checks for installer boundaries; no network, Wine or account access."""
import contextlib
import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('relay_installer', Path(__file__).with_name('install.py'))
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)

class InstallerChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def archive(self, items):
        path = self.root / 'input.tar'
        with tarfile.open(path, 'w') as archive:
            for name, link in items:
                entry = tarfile.TarInfo(name)
                if link is not None:
                    entry.type = tarfile.SYMTYPE; entry.linkname = link
                    archive.addfile(entry)
                else:
                    data = b'verified payload'; entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
        return path
    def test_checksum_rejects_tampered_download(self):
        path = self.root / 'asset'; path.write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError, 'Checksum mismatch'):
            setup.verify(path, {'sha256': hashlib.sha256(b'expected').hexdigest()})
    def test_existing_verified_cache_does_not_download(self):
        path = self.root / 'asset'; path.write_bytes(b'expected')
        with patch.object(setup, 'run', side_effect=AssertionError('No download allowed')):
            self.assertEqual(setup.fetch({'file':'asset','sha256':hashlib.sha256(b'expected').hexdigest()}, self.root), path)
    def test_refreshes_old_cache_only_after_download_matches(self):
        target = self.root / 'launcher.exe'
        target.write_bytes(b'previous build')
        item = {'file': target.name, 'url': 'https://example.invalid/launcher.exe',
                'sha256': hashlib.sha256(b'current build').hexdigest()}
        for payload in (b'unexpected build', b'current build'):
            with patch.object(setup, 'run', side_effect=lambda cmd: Path(cmd[-2]).write_bytes(payload)):
                if payload == b'unexpected build':
                    with self.assertRaisesRegex(RuntimeError, 'Checksum mismatch'):
                        setup.fetch(item, self.root)
                    self.assertEqual(target.read_bytes(), b'previous build')
                else:
                    self.assertEqual(setup.fetch(item, self.root).read_bytes(), payload)
    def test_renamed_github_asset_uses_id_and_verifies_download(self):
        item = dict(setup.MANIFEST['support'], sha256=hashlib.sha256(b'archive').hexdigest())
        for payload in (b'wrong file', b'archive'):
            def respond(command):
                if command[-1] == item['url']:
                    raise subprocess.CalledProcessError(22, command)
                self.assertEqual(command[-3:], ['--header', 'Accept: application/octet-stream',
                                                item['github_asset_url']])
                Path(command[command.index('--output') + 1]).write_bytes(payload)
            with patch.object(setup, 'run', side_effect=respond):
                if payload == b'wrong file':
                    with self.assertRaisesRegex(RuntimeError, 'Checksum mismatch'):
                        setup.fetch(item, self.root)
                    self.assertFalse((self.root / item['file']).exists())
                else:
                    self.assertEqual(setup.fetch(item, self.root).read_bytes(), payload)

    def test_missing_publisher_link_uses_selected_file(self):
        item = {'file': 'launcher.exe', 'publisher': 'Publisher', 'url': 'https://example.invalid/'}
        selected = self.root / 'New Version.exe'
        selected.write_bytes(b'new signed version')
        def verify(stream, metadata, cache):
            self.assertEqual(stream.read(), selected.read_bytes())
            self.assertEqual(metadata, item)
        with patch.object(setup, 'download', side_effect=subprocess.CalledProcessError(22, 'curl')), \
             patch.object(setup, 'choose_publisher_installer', return_value=selected) as choose, \
             patch('publisher_installer.verify_publisher', side_effect=verify):
            target = setup.fetch(item, self.root)
        choose.assert_called_once_with(item)
        self.assertEqual(target.read_bytes(), selected.read_bytes())

    def test_publisher_landing_page_offers_file_selection(self):
        item = {'file': 'launcher.exe', 'publisher': 'Publisher'}
        selected = self.root / 'downloaded.exe'
        selected.write_bytes(b'MZ updated launcher')
        with patch.object(setup, 'download', side_effect=lambda item, path: path.write_text('<html>')), \
             patch.object(setup, 'choose_publisher_installer', return_value=selected), \
             patch('publisher_installer.verify_publisher') as verify:
            self.assertEqual(setup.fetch(item, self.root).read_bytes(), selected.read_bytes())
        verify.assert_called_once()

    def test_invalid_selected_installer_preserves_cache(self):
        item = {'file': 'launcher.exe', 'publisher': 'Publisher'}
        target = self.root / item['file']
        target.write_bytes(b'previous verified installer')
        selected = self.root / 'other.exe'
        selected.write_bytes(b'different publisher')
        with patch('publisher_installer.verify_publisher', side_effect=ValueError('wrong publisher')):
            with self.assertRaisesRegex(ValueError, 'wrong publisher'):
                setup.fetch_publisher(item, self.root, selected)
        self.assertEqual(target.read_bytes(), b'previous verified installer')

    def test_regional_runtime_does_not_download_another_launcher(self):
        with patch.object(setup.sys, 'argv', ['install.py', '--prepare-only', '--regional-runtime', '--plan']), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            setup.main()
        self.assertNotIn(setup.MANIFEST['installer']['url'], output.getvalue())

    def test_extract_rejects_parent_traversal(self):
        path = self.archive([('../escape',None)])
        with self.assertRaisesRegex(RuntimeError, 'Unsafe archive'):
            setup.unpack(path,self.root/'out')
        self.assertFalse((self.root/'escape').exists())
    def test_extract_rejects_escaping_symlink(self):
        path = self.archive([('link','../outside')])
        with self.assertRaisesRegex(RuntimeError, 'Unsafe archive'):
            setup.unpack(path,self.root/'out')
    def test_extract_rejects_file_under_symlink(self):
        path = self.archive([('link','inside'),('link/file',None)])
        with self.assertRaisesRegex(RuntimeError, 'nested under a symlink'):
            setup.unpack(path,self.root/'out')
    def test_extract_keeps_safe_internal_symlink(self):
        path = self.archive([('inside',None),('link','inside')])
        setup.unpack(path,self.root/'out')
        self.assertEqual((self.root/'out/link').read_bytes(),b'verified payload')
    def test_extract_refuses_unowned_nonempty_directory(self):
        path = self.archive([('file',None)])
        output = self.root/'out';output.mkdir();(output/'mine').write_text('keep')
        with self.assertRaisesRegex(RuntimeError, 'Incomplete extraction'):
            setup.unpack(path,output)
        self.assertEqual((output/'mine').read_text(),'keep')
    def test_confirmation_cannot_be_silently_accepted_without_terminal(self):
        with patch.object(setup.sys.stdin,'isatty',return_value=False):
            with self.assertRaisesRegex(RuntimeError,'Interactive confirmation'):
                setup.confirm('Install?')
    def test_gui_confirmation_uses_button_response_without_a_terminal(self):
        with patch.object(setup,'GUI',True), patch.object(setup.sys,'stdin',io.StringIO('y\n')), contextlib.redirect_stdout(io.StringIO()) as output:
            setup.confirm('Download runtime?')
        self.assertIn('@@LINEAGE_SETUP@@',output.getvalue())
        self.assertIn('"kind": "prompt"',output.getvalue())
    def test_gui_decline_stops_setup(self):
        with patch.object(setup,'GUI',True), patch.object(setup.sys,'stdin',io.StringIO('n\n')), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError,'Cancelled'):
                setup.confirm('Download runtime?')
    def test_gui_closed_pipe_is_not_approval(self):
        with patch.object(setup,'GUI',True), patch.object(setup.sys,'stdin',io.StringIO('')), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError,'window closed'):
                setup.confirm('Download runtime?')
    def test_plan_never_changes_files_or_runs_commands(self):
        with patch.object(setup.sys,'argv',['install.py','--plan']), patch.object(setup,'run',side_effect=AssertionError('No execution allowed')), contextlib.redirect_stdout(io.StringIO()) as output:
            setup.main()
        self.assertIn('official installer',output.getvalue())
        for dependency in ('x87_sidecar', 'metal_renderer_source', 'rustup_init'):
            self.assertIn(setup.MANIFEST[dependency]['url'], output.getvalue())

if __name__ == '__main__':
    unittest.main()
