import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools import playtest as p
from tools import save_backups as saves
from tools import release_info
from tests.test_desmume_save import dsv


class PlaytestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.battery = self.root / 'Battery'
        self.battery.mkdir()
        self.config = self.root / 'playtest.json'
        self.store = self.root / 'snapshots'
        self.source = self.battery / 'old-experiment.dsv'
        self.source.write_bytes(dsv(b'opaque current progress\x00\xff'))
        self.destination = p.configure(self.battery, self.config)
        self.rom = self.root / p.ROM.name
        self.candidate = self.root / 'candidate.nds'
        for name, value in (('ROM', self.rom), ('CANDIDATE', self.candidate), ('RELEASES', self.root/'releases')):
            patcher = patch.object(p, name, value); patcher.start(); self.addCleanup(patcher.stop)
        self.history = self.root / 'history.json'
        patcher = patch.object(release_info, 'HISTORY', self.history)
        patcher.start(); self.addCleanup(patcher.stop)
        self.candidate.write_bytes(b'new rom')
        p.w.write_json(self.candidate.with_suffix('.build.json'), {
            'output_rom_sha256': p.w.sha256(b'new rom'), 'release_version': '9.9.9', 'release_date': '2026-10-23'})

    def setup_qualified(self):
        from tools import combat_profile
        self.profile = 'tasm-test-qualified'
        self.version = '9.9.9'
        self.digest = p.w.sha256(b'new rom')
        self.recipe = self.root / 'reference/gameplay_profile.json'
        self.recipe.parent.mkdir()
        self.mods = self.root / 'mods'; self.mods.mkdir()
        (self.mods / 'move.gmb').write_bytes(b'move')
        data = {'schema_version': 1, 'profile': self.profile, 'release_version': self.version,
                'required_overlays': {'move.gmb': p.w.sha256(b'move')}}
        self.recipe.write_text(json.dumps(data))
        self.canonical = self.root / 'build' / f'version-{self.version}-final'
        self.canonical.mkdir(parents=True)
        (self.canonical / 'gameplay_profile.json').write_bytes(self.recipe.read_bytes())
        (self.canonical / 'Versioned.nds').write_bytes(b'new rom')
        self.meta = self.canonical / 'Versioned.build.json'
        p.w.write_json(self.meta, {'schema_version': 1, 'release_version': self.version,
                                 'output_rom_sha256': self.digest,
                                 'clean_rom_sha256': p.w.sha256(b'clean'),
                                 'clean_glob_sha256': p.w.sha256(b'glob')})
        for patcher in (patch.object(p.mod, 'ROOT', self.root),
                        patch.object(p.mod, 'load_clean', return_value=(b'clean', b'glob', {'entries': [{'name': 'move.gmb'}]})),
                        patch.dict(release_info.PROFILE_INFO, {self.profile: {'version': self.version, 'rom_sha256': self.digest}}),
                        patch.object(release_info, 'PROFILES', (*release_info.PROFILES, self.profile))):
            patcher.start(); self.addCleanup(patcher.stop)
        return combat_profile

    def test_reuse_qualified_publishes_without_rebuild_and_preserves_save(self):
        self.setup_qualified()
        self.rom.write_bytes(b'previous')
        p.adopt(self.source, self.destination, self.store)
        before = self.destination.read_bytes()
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main') as rebuild:
            self.assertEqual(p.build(self.mods, self.config, self.store, self.digest, True), 0)
            rebuild.assert_not_called()
        self.assertEqual(self.rom.read_bytes(), b'new rom')
        self.assertEqual(self.destination.read_bytes(), before)
        self.assertEqual((p.RELEASES / p.w.sha256(b'previous') / self.rom.name).read_bytes(), b'previous')

    def test_reuse_publication_failure_restores_rom_and_save(self):
        self.setup_qualified()
        p.adopt(self.source, self.destination, self.store)
        before = self.destination.read_bytes()
        self.rom.write_bytes(b'previous')
        old_log = b'previous metadata'
        self.rom.with_suffix('.build.json').write_bytes(old_log)
        write = p.w.atomic_write
        failed = False
        def fail_after_stable_log(target, data, sources=()):
            nonlocal failed
            write(target, data, sources)
            if Path(target) == self.rom.with_suffix('.build.json') and not failed:
                failed = True
                raise OSError('injected reuse failure')
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main') as rebuild:
            with patch.object(p.w, 'atomic_write', side_effect=fail_after_stable_log):
                with self.assertRaisesRegex(OSError, 'injected reuse failure'):
                    p.build(self.mods, self.config, self.store, self.digest, True)
            rebuild.assert_not_called()
        self.assertEqual(self.rom.read_bytes(), b'previous')
        self.assertEqual(self.rom.with_suffix('.build.json').read_bytes(), old_log)
        self.assertEqual(self.destination.read_bytes(), before)

    def test_reuse_without_expected_hash_does_not_open_or_checkpoint_battery(self):
        with patch.object(p, 'current_save') as current, patch.object(p, 'preserve') as preserve:
            with self.assertRaisesRegex(ValueError, 'expected qualified SHA256'):
                p.build(config=self.config, store=self.store, reuse_qualified=True)
            current.assert_not_called()
            preserve.assert_not_called()

    def test_reuse_qualified_rejects_drift_before_stable_write(self):
        self.setup_qualified()
        self.rom.write_bytes(b'previous')
        original_recipe = self.recipe.read_bytes()
        original_meta = self.meta.read_bytes()
        checks = [
            lambda: (self.canonical / 'gameplay_profile.json').unlink(),
            lambda: (self.canonical / 'gameplay_profile.json').write_bytes(b'different'),
            lambda: (self.canonical / 'Versioned.nds').write_bytes(b'wrong'),
            lambda: self.meta.write_text('{}'),
            lambda: self.meta.write_text(json.dumps({**json.loads(original_meta), 'research_only': True})),
            lambda: self.meta.write_text(json.dumps({'schema_version': 1, 'release_version': self.version, 'output_rom_sha256': self.digest, 'clean_rom_sha256': 'bad', 'clean_glob_sha256': p.w.sha256(b'glob')})),
            lambda: (self.mods / 'move.gmb').write_bytes(b'wrong'),
            lambda: self.recipe.write_text(json.dumps({'schema_version': 1, 'profile': self.profile, 'release_version': '1.0.0'})),
        ]
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main') as rebuild:
            for mutate in checks:
                (self.canonical / 'gameplay_profile.json').write_bytes(original_recipe)
                self.recipe.write_bytes(original_recipe)
                (self.canonical / 'Versioned.nds').write_bytes(b'new rom')
                self.meta.write_bytes(original_meta)
                (self.mods / 'move.gmb').write_bytes(b'move')
                mutate()
                with self.subTest(mutate=mutate), self.assertRaises((ValueError, OSError)):
                    p.build(self.mods, self.config, self.store, self.digest, True)
                self.assertEqual(self.rom.read_bytes(), b'previous')
            with self.assertRaises(ValueError): p.build(self.mods, self.config, self.store, None, True)
            with self.assertRaises(ValueError): p.build(self.mods, self.config, self.store, '0' * 64, True)
            rebuild.assert_not_called()

    def test_qualified_hash_rejects_before_install_and_keeps_checkpoint(self):
        self.rom.write_bytes(b'previous')
        p.adopt(self.source, self.destination, self.store)
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
            with self.assertRaisesRegex(ValueError, 'qualified SHA256'):
                p.build(config=self.config, store=self.store, expected_sha256='0' * 64)
        self.assertEqual(self.rom.read_bytes(), b'previous')
        self.assertTrue(list(self.store.glob('before-build-*')))
        self.assertFalse(self.history.exists())

    def test_status_fresh_clone_and_changed_save(self):
        import contextlib, io
        with patch.object(p.mod, 'ROOT', self.root), patch.object(p.mod, 'DEFAULT_ROM', self.root/'missing.nds'):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                p.workspace_status(True, self.root/'missing.json', self.store)
            self.assertIn('builds and labs unavailable', out.getvalue())
            self.assertIn('Battery configuration or save unavailable', out.getvalue())
            p.adopt(self.source, self.destination, self.store)
            with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
                p.build(config=self.config, store=self.store)
            self.destination.write_bytes(dsv(b'later save'))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                p.workspace_status(True, self.config, self.store)
            self.assertIn('changed since publication (normal after play)', out.getvalue())

    def test_raw_release_guard_allows_only_identical_protected_bytes(self):
        with patch.object(p.w, 'PROJECT', self.root):
            for relative in ('build/Spider-Man-WoS-modded.nds',
                             'build/releases/hash/Spider-Man-WoS-modded.nds',
                             'build/version-0.1.0-final/Versioned.nds'):
                target = self.root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b'published')
                p.w.guard_raw_release_output(target, b'published')
                with self.assertRaisesRegex(ValueError, 'Protected publication artifact'):
                    p.w.guard_raw_release_output(target, b'different')
                self.assertEqual(target.read_bytes(), b'published')
            p.w.guard_raw_release_output(self.root/'build/candidate/reproduction.nds', b'old release')

    def test_status_exit_codes_and_quick_save_validation(self):
        import contextlib, io
        p.adopt(self.source, self.destination, self.store)
        with patch.object(p.mod, 'ROOT', self.root), patch.object(p.mod, 'DEFAULT_ROM', self.root/'missing.nds'):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(p.workspace_status(False, self.config, self.store), 0)
            self.assertIn('DSV v0 payload', out.getvalue())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(p.workspace_status(True, self.config, self.store), 2)
            self.rom.write_bytes(b'changed')
            p.w.write_json(self.rom.with_suffix('.build.json'), {'output_rom_sha256': '0' * 64})
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(p.workspace_status(True, self.config, self.store), 1)

    def test_raw_guard_allows_new_unpublished_version_directory(self):
        with patch.object(p.w, 'PROJECT', self.root):
            ledger = self.root/'reference/releases.json'
            p.w.write_json(ledger, {'releases': [{'version': '1.0.0'}]})
            new = self.root/'build/version-2.0.0-final/Versioned.nds'
            new.parent.mkdir(parents=True)
            new.write_bytes(b'candidate')
            p.w.guard_raw_release_output(new, b'updated candidate')
            old = self.root/'build/version-1.0.0-final/Versioned.nds'
            old.parent.mkdir(parents=True)
            old.write_bytes(b'published')
            with self.assertRaisesRegex(ValueError, 'Protected publication artifact'):
                p.w.guard_raw_release_output(old, b'changed')

    def test_status_rejects_malformed_profile_and_slot_names(self):
        import contextlib, io
        reference = self.root / 'reference'
        reference.mkdir()
        p.w.write_json(reference / 'gameplay_profile.json', {
            'profile': ['invalid'], 'required_overlays': {'../escape': 'bad'}})
        with patch.object(p.mod, 'ROOT', self.root), patch.object(p.mod, 'DEFAULT_ROM', self.root/'missing.nds'):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(p.workspace_status(True, self.config, self.store), 1)
            self.assertIn('invalid selected profile', output.getvalue())
            self.assertIn('../escape', output.getvalue())

    def test_atomic_writer_protects_published_and_rollback_artifacts(self):
        with patch.object(p.w, 'PROJECT', self.root):
            p.w.write_json(self.root/'reference/releases.json', {'releases': [{'version': '1.0.0'}]})
            paths = [self.root/'build/version-1.0.0-final'/name for name in
                     ('Versioned.nds', 'Versioned.build.json', 'gameplay_profile.json')]
            paths += [self.root/'build/releases/hash'/name for name in
                      ('Spider-Man-WoS-modded.nds', 'Spider-Man-WoS-modded.build.json')]
            for path in paths:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'published')
                p.w.atomic_write(path, b'published')
                with self.assertRaisesRegex(ValueError, 'Protected publication artifact'):
                    p.w.atomic_write(path, b'changed')
                self.assertEqual(path.read_bytes(), b'published')
            new = self.root/'build/version-2.0.0-final/Versioned.nds'
            p.w.atomic_write(new, b'candidate')
            p.w.atomic_write(new, b'updated')
            self.assertEqual(new.read_bytes(), b'updated')
            stable = self.root/'build/Spider-Man-WoS-modded.nds'
            p.w.atomic_write(stable, b'publisher')
            p.w.atomic_write(stable, b'publisher rollback')
            self.assertEqual(stable.read_bytes(), b'publisher rollback')

    def test_config_and_adopt_restore_roundtrip_preserve_both_saves(self):
        self.assertEqual(p.current_save(self.config), self.destination)
        earlier = b'earlier stable save'
        self.destination.write_bytes(earlier)
        name, safety = p.adopt(self.source, self.destination, self.store)
        self.assertEqual(self.destination.read_bytes(), self.source.read_bytes())
        self.assertEqual(saves.load_snapshot(safety, self.store)[1], earlier)
        self.assertEqual(p.adopt(self.source, self.destination, self.store), (name, None))
        saves.backup(self.destination, 'early-room', self.store)
        self.destination.write_bytes(b'later room')
        safety = saves.restore('early-room', self.destination, self.store)
        self.assertEqual(self.destination.read_bytes(), self.source.read_bytes())
        self.assertEqual(saves.load_snapshot(safety, self.store)[1], b'later room')

    def test_repeated_build_keeps_rom_name_and_save_bytes(self):
        p.adopt(self.source, self.destination, self.store)
        self.rom.write_bytes(b'earlier rom'); self.candidate.write_bytes(b'new rom')
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0) as build:
            self.assertEqual(p.build('mods/one', self.config, self.store), 0)
            self.assertEqual(p.build('mods/two', self.config, self.store), 0)
        self.assertEqual([call.args[0][-1] for call in build.call_args_list], [str(self.candidate)]*2)
        self.assertEqual(self.rom.read_bytes(), b'new rom')
        archived = [path.read_bytes() for path in (self.root/'releases').rglob('*.nds')]
        self.assertIn(b'earlier rom', archived)
        self.assertEqual(self.destination.read_bytes(), self.source.read_bytes())
        self.assertEqual(len(list(self.store.glob('before-build-*'))), 1)

    def test_republish_keeps_the_original_receipt_and_history_after_more_play(self):
        p.adopt(self.source, self.destination, self.store)
        self.rom.write_bytes(b'earlier rom')
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
            self.assertEqual(p.build(config=self.config, store=self.store), 0)
            receipt = p.RELEASES / p.w.sha256(self.candidate.read_bytes()) / 'release.json'
            original = receipt.read_bytes(); history = self.history.read_bytes()
            self.destination.write_bytes(dsv(b'newer progress'))
            self.assertEqual(p.build(config=self.config, store=self.store), 0)
        self.assertEqual(receipt.read_bytes(), original)
        self.assertEqual(self.history.read_bytes(), history)
        saved = json.loads(original)
        self.assertEqual(saved['previous_rom_sha256'], p.w.sha256(b'earlier rom'))
        self.assertEqual(saves.load_snapshot(saved['battery_checkpoint'], self.store)[1], self.source.read_bytes())
        self.assertEqual(self.destination.read_bytes(), dsv(b'newer progress'))

    def test_failure_after_each_publication_write_restores_all_previous_files(self):
        p.adopt(self.source, self.destination, self.store)
        old_rom = b'earlier rom'
        old_log = json.dumps({'output_rom_sha256': p.w.sha256(old_rom)}).encode()
        old_history = json.dumps({'schema_version': 1, 'releases': []}).encode()
        stable_log = self.rom.with_suffix('.build.json')
        receipt = p.RELEASES / p.w.sha256(self.candidate.read_bytes()) / 'release.json'
        expected = {self.rom: old_rom, stable_log: old_log, receipt: None, self.history: old_history}
        write = p.w.atomic_write
        for failed_target in expected:
            with self.subTest(failed_target=failed_target.name):
                self.rom.write_bytes(old_rom); stable_log.write_bytes(old_log); self.history.write_bytes(old_history)
                failed = False
                def fail_after_write(target, data, sources=()):
                    nonlocal failed
                    write(target, data, sources)
                    if Path(target) == failed_target and not failed:
                        failed = True
                        raise OSError('injected publication failure')
                with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
                    with patch.object(p.w, 'atomic_write', side_effect=fail_after_write):
                        with self.assertRaisesRegex(OSError, 'injected publication failure'):
                            p.build(config=self.config, store=self.store)
                self.assertTrue(failed)
                for target, data in expected.items():
                    self.assertEqual(target.read_bytes() if target.exists() else None, data)
                backup = p.RELEASES / p.w.sha256(old_rom) / self.rom.name
                self.assertEqual(backup.read_bytes(), old_rom)
                self.assertEqual(backup.with_suffix('.build.json').read_bytes(), old_log)
                self.assertEqual(self.destination.read_bytes(), self.source.read_bytes())

    def test_failed_first_publication_removes_partial_installation(self):
        receipt = p.RELEASES / p.w.sha256(self.candidate.read_bytes()) / 'release.json'
        write = p.w.atomic_write
        def fail_after_history(target, data, sources=()):
            write(target, data, sources)
            if Path(target) == self.history: raise OSError('history write failed')
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
            with patch.object(p.w, 'atomic_write', side_effect=fail_after_history):
                with self.assertRaisesRegex(OSError, 'history write failed'):
                    p.build(config=self.config, store=self.store)
        for target in (self.rom, self.rom.with_suffix('.build.json'), receipt, self.history):
            self.assertFalse(target.exists())

    def test_rollback_continues_if_one_recovery_write_fails(self):
        self.rom.write_bytes(b'earlier rom')
        stable_log = self.rom.with_suffix('.build.json'); stable_log.write_bytes(b'old metadata')
        write = p.w.atomic_write
        def fail_metadata(target, data, sources=()):
            if Path(target) == stable_log:
                if data != b'old metadata': write(target, data, sources)
                raise OSError('metadata locked')
            write(target, data, sources)
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
            with patch.object(p.w, 'atomic_write', side_effect=fail_metadata):
                with self.assertRaisesRegex(OSError, 'rollback incomplete.*Backups:'):
                    p.build(config=self.config, store=self.store)
        self.assertEqual(self.rom.read_bytes(), b'earlier rom')
        backup = p.RELEASES / p.w.sha256(b'earlier rom') / stable_log.name
        self.assertEqual(backup.read_bytes(), b'old metadata')

    def test_bad_candidate_metadata_or_receipt_blocks_installation(self):
        self.rom.write_bytes(b'earlier rom')
        log = self.candidate.with_suffix('.build.json'); metadata = log.read_bytes()
        receipt = p.RELEASES / p.w.sha256(self.candidate.read_bytes()) / 'release.json'
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
            log.unlink()
            with self.assertRaises(FileNotFoundError): p.build(config=self.config, store=self.store)
            log.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'metadata'): p.build(config=self.config, store=self.store)
            log.write_bytes(metadata)
            p.w.write_json(receipt, {'schema_version': 1, 'rom_sha256': 'wrong', 'version': '9.9.9'})
            with self.assertRaisesRegex(ValueError, 'receipt'): p.build(config=self.config, store=self.store)
        self.assertEqual(self.rom.read_bytes(), b'earlier rom')

    def test_existing_rollback_metadata_must_match_before_installation(self):
        old_rom, old_log = b'earlier rom', b'exact prior composition'
        self.rom.write_bytes(old_rom)
        stable_log = self.rom.with_suffix('.build.json'); stable_log.write_bytes(old_log)
        backup = p.RELEASES / p.w.sha256(old_rom) / self.rom.name
        p.w.atomic_write(backup, old_rom)
        backup_log = backup.with_suffix('.build.json'); backup_log.write_bytes(b'corrupted metadata')
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', return_value=0):
            with self.assertRaisesRegex(ValueError, 'metadata rollback copy differs'):
                p.build(config=self.config, store=self.store)
            self.assertEqual(self.rom.read_bytes(), old_rom)
            self.assertEqual(stable_log.read_bytes(), old_log)
            self.assertEqual(backup_log.read_bytes(), b'corrupted metadata')
            self.assertFalse(self.history.exists())
            backup_log.write_bytes(old_log)
            self.assertEqual(p.build(config=self.config, store=self.store), 0)
        self.assertEqual(backup_log.read_bytes(), old_log)

    def test_live_emulator_blocks_build_before_backup_or_rom_write(self):
        self.destination.write_bytes(b'progress')
        result = subprocess.CompletedProcess([], 0, '"DeSmuME_0.9.13_x64.exe","42"\n', '')
        with patch.object(p.os, 'name', 'nt'), patch.object(p.subprocess, 'run', return_value=result):
            with self.assertRaisesRegex(ValueError, 'close DeSmuME'):
                p.assert_closed()
        with patch.object(p, 'assert_closed', side_effect=ValueError('close DeSmuME')):
            with patch.object(p.mod, 'main') as build:
                with self.assertRaises(ValueError): p.build('mods', self.config, self.store)
                build.assert_not_called()
        self.assertFalse(self.store.exists())
        self.assertEqual(self.destination.read_bytes(), b'progress')

    def test_invalid_save_or_changed_save_blocks_publication(self):
        self.rom.write_bytes(b'earlier rom'); self.candidate.write_bytes(b'candidate rom')
        self.destination.write_bytes(b'invalid wrapper')
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main') as build:
            with self.assertRaisesRegex(ValueError, 'footer'): p.build('mods', self.config, self.store)
            build.assert_not_called()
        p.adopt(self.source, self.destination, self.store)
        def changed_during_build(argv):
            self.destination.write_bytes(dsv(b'changed progress')); return 0
        with patch.object(p, 'assert_closed'), patch.object(p.mod, 'main', side_effect=changed_during_build):
            with self.assertRaisesRegex(ValueError, 'changed during build'): p.build('mods', self.config, self.store)
        self.assertEqual(self.rom.read_bytes(), b'earlier rom')

    def test_launcher_uses_same_rom_and_backs_up_progress(self):
        exe = self.root/'DeSmuME.exe'; exe.write_bytes(b'placeholder')
        p.configure(self.battery, self.config, exe)
        p.adopt(self.source, self.destination, self.store); self.rom.write_bytes(b'placeholder')
        for preset in ('current', 'jit-preview', 'renderer-preview'):
            with self.subTest(preset=preset):
                with patch.object(p, 'assert_closed'), patch.object(p.w, 'validate_rom'), patch.object(p.subprocess, 'Popen') as launch:
                    self.assertEqual(p.launch(self.config, self.store, preset), 0)
                launch.assert_called_once_with([str(exe.resolve()), *p.LAUNCH_PRESETS[preset], str(self.rom)],
                                              cwd=str(exe.parent))
        self.assertEqual(self.destination.read_bytes(), self.source.read_bytes())
        self.assertEqual(len(list(self.store.glob('before-play-*'))), 1)

    def test_bad_paths_configuration_and_corrupt_backup_fail_closed(self):
        for directory in ('relative', self.root/'missing'):
            with self.assertRaises(ValueError): p.configure(directory, self.config)
        other = self.root / 'raw.sav'; other.write_bytes(b'raw')
        with self.assertRaisesRegex(ValueError, 'no format conversion'):
            p.adopt(other, self.destination, self.store)
        name = p.preserve(self.source, 'adopt', self.store)
        (self.store/name/'save.dsv').write_bytes(b'corrupt')
        with self.assertRaises(ValueError): p.adopt(self.source, self.destination, self.store)
        self.assertFalse(self.destination.exists())
        self.config.write_text(json.dumps({'schema_version':99}))
        with self.assertRaises(ValueError): p.current_save(self.config)
        self.config.write_text(json.dumps({'schema_version':1,'battery_directory':None}))
        with self.assertRaises(ValueError): p.current_save(self.config)


if __name__ == '__main__':
    unittest.main()
