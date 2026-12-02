#!/usr/bin/env python3
"""Stable DeSmuME ROM, validated battery wrapper, and exact testing checkpoints.

Save in-game and close DeSmuME before build, adopt, checkpoint, or restore.
Local configuration and snapshots stay in ignored work/. No save-state support.
"""
from __future__ import annotations
import argparse
import csv
import io
import importlib.machinery
import json
import os
import re
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mod
from tools import save_backups as saves
from tools import wos_tool as w
from tools.desmume_save import Dsv

CONFIG = mod.ROOT / 'work/playtest.json'
ROM = mod.ROOT / 'build/Spider-Man-WoS-modded.nds'
CANDIDATE = mod.ROOT / 'build/playtest-candidate/Spider-Man-WoS-modded.nds'
RELEASES = mod.ROOT / 'build/releases'
# DeSmuME0.9.13 command-line experiments. The current preset uses saved settings;
# accepted baseline is jit-preview; the shortcut selects renderer-preview
# during the current isolated renderer trial.
# This tool does not edit the INI or load save states, but the
# emulator persists its selected 3D renderer even for a command-line override.
# Sources: release_0_9_13/src/commandline.cpp and frontend/windows/main.cpp.
# JIT12 performance is player-confirmed; renderer previews need separate validation.
LAUNCH_PRESETS = {
    'current': (),
    'jit-preview': ('--jit-enable', '--jit-size', '12'),
    'renderer-preview': ('--jit-enable', '--jit-size', '12',
                         '--3d-render', 'autogl', '--gpu-resolution-multiplier', '1'),
    'performance-preview': ('--preload-rom', '--jit-enable', '--jit-size', '12'),
    'hd-preview': ('--preload-rom', '--jit-enable', '--jit-size', '12',
                   '--3d-render', 'autogl', '--gpu-resolution-multiplier', '2'),
}


def assert_closed():
    """Fail before mutations if a DeSmuME process is running on Windows."""
    if os.name != 'nt':
        return
    result = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], check=True,
                            capture_output=True, text=True, timeout=15)
    if any(row and 'desmume' in row[0].casefold()
           for row in csv.reader(io.StringIO(result.stdout))):
        raise ValueError('Save in-game and close DeSmuME first; no files changed')


def validate_battery_dir(value):
    if not isinstance(value, (str, os.PathLike)):
        raise ValueError('Battery directory must be a path')
    directory = Path(value)
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError('Use the actual absolute DeSmuME Battery directory')
    if directory.is_symlink():
        raise ValueError('Battery directory symlinks are unsupported')
    directory = w.safe_output(directory)
    if directory.is_relative_to(saves.STORE.resolve()):
        raise ValueError('Battery directory must be outside snapshot storage')
    return directory


def configure(battery_dir, config=CONFIG, emulator=None):
    directory = validate_battery_dir(battery_dir)
    data = {'schema_version': 1, 'battery_directory': str(directory)}
    if Path(config).exists():
        old = json.loads(Path(config).read_text(encoding='utf-8'))
        if old.get('schema_version') == 1 and old.get('emulator'): data['emulator'] = old['emulator']
    if emulator is not None:
        data['emulator'] = str(emulator_path(emulator))
    w.write_json(config, data)
    return directory / (ROM.stem + '.dsv')


def emulator_path(value):
    path = Path(value)
    if not path.is_absolute() or not path.is_file() or path.suffix.lower() != '.exe' or path.is_symlink():
        raise ValueError('Use the actual absolute DeSmuME executable path')
    return path.resolve()


def inspect_save(path):
    return Dsv.parse(saves.read_save(path))


def current_save(config=CONFIG):
    data = json.loads(Path(config).read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('schema_version') != 1:
        raise ValueError('Invalid playtest configuration')
    directory = validate_battery_dir(data.get('battery_directory', ''))
    return saves.save_path(directory / (ROM.stem + '.dsv'))


def preserve(path, prefix, store=saves.STORE):
    """Idempotent content-addressed backup, with integrity checks on reuse."""
    path = saves.save_path(path)
    data = saves.read_save(path)
    name = prefix + '-' + path.suffix.lower()[1:] + '-' + w.sha256(data)
    directory = saves.snapshot_path(store, name)
    if directory.exists():
        metadata, old = saves.load_snapshot(name, store)
        if old != data or metadata['suffix'] != path.suffix.lower():
            raise ValueError('Existing safety snapshot differs')
    else:
        saves.backup(path, name, store)
    return name


def adopt(source, destination, store=saves.STORE):
    """Copy progress to the stable ROM association; retain both original saves."""
    source = saves.save_path(source)
    if source.suffix.lower() != '.dsv':
        raise ValueError('DeSmuME playtests require .dsv; no format conversion')
    inspect_save(source)
    name = preserve(source, 'adopt', store)
    safety = saves.restore(name, destination, store)
    return name, safety


def qualified_candidate(mods, expected_sha256):
    """Read the registered canonical release only after validating its inputs."""
    from tools import combat_profile, oscorp_resources, release_info, tasm_kit
    if expected_sha256 is None:
        raise ValueError('Reuse requires an expected qualified SHA256')
    recipe_path = mod.ROOT / 'reference/gameplay_profile.json'
    recipe_bytes = recipe_path.read_bytes()
    recipe = json.loads(recipe_bytes)
    if not isinstance(recipe, dict):
        raise ValueError('Invalid active gameplay recipe')
    profile = recipe.get('profile')
    info = release_info.PROFILE_INFO.get(profile, {}) if isinstance(profile, str) else {}
    version = info.get('version')
    pin = info.get('rom_sha256')
    if (not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version)
            or recipe.get('release_version') != version or not isinstance(pin, str)
            or not re.fullmatch(r'[0-9a-f]{64}', pin) or pin != expected_sha256.lower()):
        raise ValueError('Active version, profile or registered ROM pin differs from qualified SHA256')
    folder = mod.ROOT / 'build' / f'version-{version}-final'
    if (folder / 'gameplay_profile.json').read_bytes() != recipe_bytes:
        raise ValueError('Canonical and active recipes differ')
    candidate = (folder / 'Versioned.nds').read_bytes()
    metadata = (folder / 'Versioned.build.json').read_bytes()
    log = json.loads(metadata)
    if (not isinstance(log, dict) or log.get('schema_version') != 1 or log.get('research_only')
            or log.get('release_version') != version or log.get('output_rom_sha256') != pin
            or w.sha256(candidate) != pin):
        raise ValueError('Canonical ROM or build metadata differs from registered release')
    clean, glob, manifest = mod.load_clean()
    if log.get('clean_rom_sha256') != w.sha256(clean) or log.get('clean_glob_sha256') != w.sha256(glob):
        raise ValueError('Canonical build metadata differs from clean inputs')
    added = oscorp_resources.EXTRA_NAMES
    if tasm_kit.uses_kit(profile):
        added = (*added, *tasm_kit.EXTRA_NAMES)
    overlay = mod.overlay_files(mod.project_path(mods), [e['name'] for e in manifest['entries']], added_names=added)
    if combat_profile.load_recipe(recipe_path, overlay) != profile:
        raise ValueError('Active gameplay profile is invalid')
    return candidate, metadata


def build(mods='mods', config=CONFIG, store=saves.STORE, expected_sha256=None, reuse_qualified=False):
    if expected_sha256 is not None and not re.fullmatch(r'[0-9a-fA-F]{64}', expected_sha256):
        raise ValueError('Expected qualified SHA256 must be 64 hexadecimal characters')
    if reuse_qualified and expected_sha256 is None:
        raise ValueError('Reuse requires an expected qualified SHA256')
    assert_closed()
    path = current_save(config)
    if path.exists(): inspect_save(path)
    snapshot = preserve(path, 'before-build', store) if path.exists() else None
    # The build never writes a battery save. mod.main validates the clean ROM,
    # entire overlay, and every rebuilt resource before atomic ROM publication.
    if reuse_qualified:
        candidate, candidate_log = qualified_candidate(mods, expected_sha256)
    else:
        result = mod.main(['build', '--mods', str(mods), '-o', str(CANDIDATE)])
        if result:
            return result
    assert_closed()
    if snapshot and saves.read_save(path) != saves.load_snapshot(snapshot, store)[1]:
        raise ValueError('Battery save changed during build; keep DeSmuME closed')
    if not reuse_qualified:
        candidate = CANDIDATE.read_bytes()
        candidate_log = CANDIDATE.with_suffix('.build.json').read_bytes()
    previous = ROM.read_bytes() if ROM.exists() else None
    release_log = json.loads(candidate_log)
    digest = w.sha256(candidate)
    if expected_sha256 is not None and digest != expected_sha256.lower():
        raise ValueError(f'Candidate SHA256 {digest} differs from expected qualified SHA256 {expected_sha256}')
    if not isinstance(release_log, dict) or release_log.get('output_rom_sha256') != digest:
        raise ValueError('Candidate build metadata does not identify this ROM')
    version = release_log.get('release_version')
    if version:
        from tools import release_info
        release_info.check_version_reuse(version, digest)
    stable_log = ROM.with_suffix('.build.json')
    previous_log = stable_log.read_bytes() if stable_log.exists() else None
    receipt = RELEASES / digest / 'release.json'
    old_receipt = receipt.read_bytes() if receipt.exists() else None
    if old_receipt is not None:
        published = json.loads(old_receipt)
        if (not isinstance(published, dict) or published.get('schema_version') != 1
                or published.get('rom_sha256') != digest or published.get('version') != version):
            raise ValueError('Existing release receipt differs; refusing publication')
    before = {ROM: previous, stable_log: previous_log, receipt: old_receipt}
    if version:
        history = release_info.HISTORY
        before[history] = history.read_bytes() if history.exists() else None
    for target in before: w.safe_output(target)
    if previous is not None:
        rollback = RELEASES / w.sha256(previous) / ROM.name
        if rollback.exists() and rollback.read_bytes() != previous:
            raise ValueError('Existing ROM rollback copy differs; refusing publication')
        if not rollback.exists(): w.atomic_write(rollback, previous, (mod.DEFAULT_ROM,))
        if previous_log is not None:
            rollback_log = rollback.with_suffix('.build.json')
            if rollback_log.exists() and rollback_log.read_bytes() != previous_log:
                raise ValueError('Existing build metadata rollback copy differs; refusing publication')
            if not rollback_log.exists(): w.atomic_write(rollback_log, previous_log)
    try:
        w.atomic_write(ROM, candidate, (mod.DEFAULT_ROM,))
        if ROM.read_bytes() != candidate: raise ValueError('Published ROM differs from validated candidate')
        w.atomic_write(stable_log, candidate_log)
        if old_receipt is None:
            w.write_json(receipt, {
                'schema_version': 1, 'rom_sha256': digest, 'version': version,
                'previous_rom_sha256': w.sha256(previous) if previous is not None else None,
                'battery_checkpoint': snapshot, 'stable_rom': str(ROM),
                'battery_sha256': w.sha256(saves.read_save(path)) if path.exists() else None})
        if version:
            release_info.register_release(version, digest, date=release_log.get('release_date'),
                                          previous=w.sha256(previous) if previous is not None else None)
    except BaseException as error:
        failures = []
        for target, data in reversed(tuple(before.items())):
            try:
                if (target.read_bytes() if target.exists() else None) == data: continue
                if data is None: target.unlink()
                else: w.atomic_write(target, data, (mod.DEFAULT_ROM,))
            except (OSError, ValueError) as recovery_error:
                failures.append(f'{target}: {recovery_error}')
        if failures:
            raise OSError(f'Publication failed; rollback incomplete: {failures}. Backups: {RELEASES}') from error
        raise
    print(f'Always open: {ROM}')
    print(f'Continue uses: {path}')
    if snapshot:
        print(f'Pre-build checkpoint: {snapshot}')
    else:
        print('No stable battery save yet. Adopt an existing .dsv or save in-game once.')
    return 0


def launch(config=CONFIG, store=saves.STORE, preset='current'):
    assert_closed()
    if preset not in LAUNCH_PRESETS: raise ValueError('Unknown DeSmuME launch preset')
    data = json.loads(Path(config).read_text(encoding='utf-8'))
    exe = emulator_path(data.get('emulator', ''))
    path = current_save(config)
    if not ROM.is_file(): raise ValueError('Stable ROM has not been built')
    w.validate_rom(ROM.read_bytes(), target=True)
    if path.exists():
        inspect_save(path)
        print(f'Progress backed up: {preserve(path, "before-play", store)}')
    subprocess.Popen([str(exe), *LAUNCH_PRESETS[preset], str(ROM)], cwd=str(exe.parent))
    print('Opened the stable ROM in DeSmuME. Choose Continue, then save in-game before closing.')
    if preset != 'current': print(f'Preview preset: {preset}; performance and visuals still need player checks.')
    return 0


def list_snapshots(store=saves.STORE):
    if not Path(store).exists():
        print('No checkpoints yet.')
        return
    for directory in sorted(Path(store).iterdir(), key=lambda p: p.name):
        if directory.is_dir() and not directory.name.startswith(saves.STAGING_PREFIX):
            metadata, _ = saves.load_snapshot(directory.name, store)
            print(f'{directory.name}: {metadata["size"]} bytes; {metadata["sha256"]}')


def workspace_status(hash_files=False, config=None, store=None):
    """Inspect local inputs; --hash returns 1 for mismatch, 2 for unavailable."""
    from tools import release_info
    config = CONFIG if config is None else Path(config)
    store = saves.STORE if store is None else Path(store)
    root = mod.ROOT
    recipe = root / 'reference/gameplay_profile.json'
    failures, unavailable = [], []
    def read_json(path):
        try:
            obj = json.loads(path.read_text(encoding='utf-8'))
            return obj if isinstance(obj, dict) else None
        except (OSError, ValueError):
            return None
    def check(label, actual, expected):
        if actual is None or expected is None:
            unavailable.append(label)
            print(f'{label}: unavailable')
        elif actual != expected:
            failures.append(label)
            print(f'{label}: MISMATCH ({actual} != {expected})')
        else:
            print(f'{label}: matches ({actual})')
    def digest(path):
        return w.sha256(path.read_bytes()) if path.is_file() else None
    metadata = read_json(ROM.with_suffix('.build.json')) or {}
    active = read_json(recipe) or {}
    history = read_json(root / 'reference/releases.json') or {}
    rows = history.get('releases', [])
    latest = rows[-1] if isinstance(rows, list) and rows and isinstance(rows[-1], dict) else {}
    version = metadata.get('release_version')
    profile = active.get('profile')
    pin = release_info.PROFILE_INFO.get(profile, {}) if isinstance(profile, str) else {}
    if profile is not None and not isinstance(profile, str):
        failures.append('invalid selected profile')
    print(f'Clean ROM: {mod.DEFAULT_ROM} ({"available" if mod.DEFAULT_ROM.is_file() else "missing; builds and labs unavailable"})')
    print(f'Stable ROM: {ROM} ({"available" if ROM.is_file() else "missing"})')
    libs = root / 'work/research-libs'
    found = importlib.machinery.PathFinder.find_spec('keystone', [str(libs)]) or importlib.machinery.PathFinder.find_spec('keystone')
    print('Keystone assembler: ' + ('available' if found else 'missing; assembler-dependent builds unavailable'))
    for label, path in (('Emulator workspace', root / 'work/emulator'), ('Research libraries', libs),
                        ('Documentation contract', root / 'reference/doc_contract.json'), ('Recipe', recipe)):
        print(f'{label}: {path} ({"available" if path.exists() else "missing"})')
    policy_ref = 'refs/remotes/origin/claude/zen-clarke-p0wo8j'
    try:
        probe = subprocess.run(['git', 'show-ref', '--verify', '--quiet', policy_ref],
                               cwd=str(root), capture_output=True, timeout=15)
        policy_state = 'available' if probe.returncode == 0 else 'missing' if probe.returncode == 1 else 'unavailable'
    except (OSError, subprocess.SubprocessError):
        policy_state = 'unavailable'
    print(f'Primary policy ref: {policy_ref} ({policy_state})')
    print(f'Selected profile: {profile or "unavailable"}; installed version: {version or "unavailable"}; latest publication: {latest.get("version", "unavailable")}')
    if version and latest.get('version'):
        print('Installed metadata versus publication: ' + ('matches' if version == latest['version'] and metadata.get('output_rom_sha256') == latest.get('rom_sha256') else 'MISMATCH'))
    path = None
    current = None
    try:
        data = json.loads(config.read_text(encoding='utf-8'))
        path = current_save(config)
        emulator = data.get('emulator')
        print(f'Emulator: {emulator or "not configured"}' + ('' if emulator and Path(emulator).is_file() else ' (unavailable)'))
        print(f'Battery: {path} ({"available" if path.is_file() else "missing"})')
        if path.is_file():
            parsed = inspect_save(path)
            current = parsed.raw
            print(f'{len(current)} bytes; SHA256 {w.sha256(current)}; DSV v0 payload {len(parsed.payload)} bytes')
        else:
            unavailable.append('battery save')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'Battery configuration or save unavailable/invalid: {exc}')
        if path is not None and path.is_file(): failures.append('invalid battery save')
        else: unavailable.append('battery configuration or save')
    if not hash_files:
        print('Use status --hash for integrity comparisons.')
        return 1 if failures else 0
    check('Clean ROM baseline', digest(mod.DEFAULT_ROM), mod.CLEAN_SHA256)
    stable_sha = digest(ROM)
    check('Stable ROM versus metadata', stable_sha, metadata.get('output_rom_sha256'))
    check('Stable ROM versus latest publication', stable_sha, latest.get('rom_sha256'))
    check('Installed version versus latest publication', version, latest.get('version'))
    check('Selected profile version versus installed', active.get('release_version'), version)
    check('Stable ROM versus selected profile pin', stable_sha, pin.get('rom_sha256'))
    if isinstance(version, str) and re.fullmatch(r'\d+\.\d+\.\d+', version):
        canonical = root / 'build' / f'version-{version}-final'
        canonical_sha = digest(canonical / 'Versioned.nds')
        sidecar = read_json(canonical / 'Versioned.build.json') or {}
        check('Canonical ROM versus stable', canonical_sha, stable_sha)
        check('Canonical sidecar versus canonical ROM', sidecar.get('output_rom_sha256'), canonical_sha)
        check('Canonical sidecar version', sidecar.get('release_version'), version)
        check('Active versus canonical recipe', digest(recipe), digest(canonical / 'gameplay_profile.json'))
    else:
        unavailable.append('canonical release')
    required = active.get('required_overlays')
    if not isinstance(required, dict) or not required:
        unavailable.append('recipe overlay hashes')
        print('Overlay hashes: unavailable; recipe missing or invalid')
    else:
        bad = []
        for name, expected in required.items():
            try:
                w.safe_name(name)
                if digest(root / 'mods' / name) != expected: bad.append(name)
            except (OSError, ValueError, TypeError): bad.append(str(name))
        if bad: failures.append('overlays')
        print(f'Overlay hashes: {len(required)-len(bad)}/{len(required)} match' + (f'; missing or changed: {", ".join(bad)}' if bad else ''))
    receipt = read_json(RELEASES / (stable_sha or '') / 'release.json') or {}
    check('Release receipt ROM', receipt.get('rom_sha256'), stable_sha)
    check('Release receipt version', receipt.get('version'), version)
    checkpoint = receipt.get('battery_checkpoint')
    if checkpoint:
        try:
            _, saved = saves.load_snapshot(checkpoint, store)
            Dsv.parse(saved)
            check('Publication checkpoint versus receipt', w.sha256(saved), receipt.get('battery_sha256'))
            if current is not None:
                print('Current battery: ' + ('matches checkpoint' if current == saved else 'changed since publication (normal after play)'))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            failures.append('checkpoint')
            print(f'Publication checkpoint invalid or missing: {exc}')
    else:
        unavailable.append('publication checkpoint')
        print('Publication checkpoint: unavailable')
    if failures: print('Verification mismatches: ' + ', '.join(failures))
    if unavailable: print('Verification unavailable: ' + ', '.join(unavailable))
    return 1 if failures else 2 if unavailable else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('configure', help='Remember the actual Battery folder')
    p.add_argument('--battery-dir', required=True)
    p.add_argument('--emulator', help='Actual absolute DeSmuME .exe path for the launcher')
    p = commands.add_parser('adopt', help='Copy existing .dsv progress to the stable ROM')
    p.add_argument('save')
    p = commands.add_parser('build', help='Back up progress and rebuild the same ROM')
    p.add_argument('--mods', default='mods')
    p.add_argument('--expected-qualified-sha256', help='Require this qualified candidate SHA256 before installation')
    p.add_argument('--reuse-qualified', action='store_true', help='Reuse the matching registered canonical release')
    for command in ('checkpoint', 'restore'):
        p = commands.add_parser(command)
        p.add_argument('name')
    commands.add_parser('list')
    p = commands.add_parser('status', help='Inspect workspace without modifying files')
    p.add_argument('--hash', action='store_true', help='Hash and compare release, recipe, overlays and battery checkpoint')
    p = commands.add_parser('launch')
    p.add_argument('--preset', choices=LAUNCH_PRESETS, default='current')
    args = parser.parse_args(argv)
    try:
        if args.command in ('adopt', 'checkpoint', 'restore', 'configure'):
            assert_closed()
        if args.command == 'configure':
            print(f'Stable battery save: {configure(args.battery_dir, emulator=args.emulator)}')
        elif args.command == 'build':
            return build(args.mods, expected_sha256=args.expected_qualified_sha256, reuse_qualified=args.reuse_qualified)
        elif args.command == 'list':
            list_snapshots()
        elif args.command == 'launch':
            return launch(preset=args.preset)
        elif args.command == 'status':
            return workspace_status(hash_files=args.hash)
        else:
            path = current_save()
            if args.command == 'adopt':
                name, safety = adopt(args.save, path)
                print(f'Copied/verified progress to {path}; source retained as {name}')
                if safety:
                    print(f'Previous stable save retained as {safety}')
            elif args.command == 'checkpoint':
                inspect_save(path)
                metadata = saves.backup(path, args.name)
                print(f'Checkpoint {args.name}: {metadata["size"]} bytes; {metadata["sha256"]}')
            elif args.command == 'restore':
                Dsv.parse(saves.load_snapshot(args.name)[1])
                safety = saves.restore(args.name, path)
                print(f'Restored/verified {args.name}. Open {ROM} and choose Continue.')
                if safety:
                    print(f'Previous progress retained as {safety}')
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
