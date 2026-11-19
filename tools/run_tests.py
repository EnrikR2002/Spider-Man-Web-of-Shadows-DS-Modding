"""Run the unit tests; on a fresh clone, count missing private inputs as skips.

A fresh clone or cloud workspace has no clean ROM, no local build/ or work/
outputs and no pinned ARM assembler (Keystone under work/research-libs). Tests
that need them error with FileNotFoundError or ImportError. While the clean ROM
is absent this runner reports exactly those errors as "private input missing"
skips and fails only on real errors. With the ROM present (a full local setup),
or with --strict, every error counts.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import subprocess
import time
import os
import tempfile
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLEAN_ROM = ROOT / 'original/Spider-Man - Web of Shadows (USA) (En,Fr).nds'
PRIVATE_DIRS = ('original', 'build', 'work', 'mods')
PRIVATE_MODULES = ('keystone', 'numpy', 'PIL')


def private_reason(exc):
    """Name the private input behind an error, or None for a real failure."""
    seen = 0
    while exc is not None and seen < 8:
        if isinstance(exc, FileNotFoundError) and exc.filename:
            path = Path(exc.filename)
            path = (path if path.is_absolute() else Path.cwd() / path).resolve()
            for folder in PRIVATE_DIRS:
                if path.is_relative_to(ROOT / folder):
                    return f'{folder}/ file'
        if isinstance(exc, ModuleNotFoundError) and exc.name in PRIVATE_MODULES:
            return f'{exc.name} module'
        if isinstance(exc, ImportError) and not isinstance(exc, ModuleNotFoundError):
            text = str(exc)
            for name in PRIVATE_MODULES:
                if f"No module named '{name}'" in text:
                    return f'{name} module'
            for folder in PRIVATE_DIRS:
                if f"No such file or directory: '{ROOT / folder}" in text:
                    return f'{folder}/ file'
        exc, seen = exc.__cause__ or exc.__context__, seen + 1
    return None


class PrivateAwareResult(unittest.TextTestResult):
    relaxed = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.private = Counter()

    def addError(self, test, err):
        reason = private_reason(err[1]) if self.relaxed else None
        if reason is None:
            super().addError(test, err)
        else:
            self.private[reason] += 1
            self.addSkip(test, f'private input missing: {reason}')

    def addSubTest(self, test, subtest, err):
        reason = None
        if err is not None and self.relaxed and not issubclass(err[0], test.failureException):
            reason = private_reason(err[1])
        if reason is None:
            super().addSubTest(test, subtest, err)
        else:
            self.private[reason] += 1
            self.addSkip(subtest, f'private input missing: {reason}')


def run(names=(), *, strict=None, verbosity=1, stream=None):
    """Run tests and return the result; strict defaults to 'clean ROM present'."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    loader = unittest.defaultTestLoader
    suite = (loader.loadTestsFromNames(names) if names
             else loader.discover(str(ROOT / 'tests')))
    strict = CLEAN_ROM.exists() if strict is None else strict
    result_class = type('Result', (PrivateAwareResult,), {'relaxed': not strict})
    runner = unittest.TextTestRunner(stream=stream or sys.stderr, verbosity=verbosity,
                                     resultclass=result_class)
    return runner.run(suite)


def digest_file(path):
    """Hash a file in bounded chunks, including on Python 3.10."""
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def isolated(names=(), *, timeout=1200, evidence, rom=None):
    """Run named or discovered modules in fresh strict processes with private evidence."""
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError('timeout must be positive')
    requested = Path(evidence)
    if requested.is_symlink():
        raise ValueError('evidence cannot be a symlink')
    evidence = requested.resolve()
    allowed = [ROOT / 'work', ROOT / 'build']
    if not evidence.is_relative_to(ROOT.resolve()) or not any(evidence.is_relative_to(p.resolve()) for p in allowed):
        raise ValueError('evidence must be under work/ or build/')
    # Release trees and other pre-existing outputs are never report destinations.
    parts = evidence.relative_to(ROOT.resolve()).parts
    if (evidence.suffix.lower() != '.json' or evidence.exists() or
            any(part.lower() in ('emulator', 'battery', 'batteries', 'save-backups') for part in parts[1:]) or
            (parts[0].lower() == 'build' and len(parts) > 1 and
             (parts[1].lower() == 'releases' or
              (parts[1].lower().startswith('version-') and parts[1].lower().endswith('-final'))))):
        raise ValueError('evidence must be new JSON outside protected publication paths')
    entries = list(names) if names else [f'tests.{p.stem}' for p in sorted((ROOT / 'tests').glob('test_*.py'))]
    def git(*args):
        return subprocess.run(['git', *args], cwd=ROOT, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, check=True).stdout
    def source_snapshot():
        diff = git('diff', '--binary', 'HEAD')
        status = git('status', '--porcelain', '--untracked-files=all')
        untracked = git('ls-files', '--others', '--exclude-standard', '-z').split(b'\0')
        untracked_hash = hashlib.sha256()
        for raw in sorted(filter(None, untracked)):
            path = ROOT / os.fsdecode(raw)
            if path.is_file():
                untracked_hash.update(raw + b'\0' + digest_file(path).encode() + b'\0')
        return {'source_revision': git('rev-parse', 'HEAD').decode().strip(),
                'source_diff_sha256': hashlib.sha256(diff).hexdigest(),
                'source_status_sha256': hashlib.sha256(status).hexdigest(),
                'untracked_content_sha256': untracked_hash.hexdigest(),
                'source_dirty': bool(status)}
    source = source_snapshot()
    report = {'schema_version': 1, 'mode': 'isolated-strict', 'status': 'running',
              **source, 'timeout_seconds': timeout, 'selected_entries': entries, 'results': []}
    if rom is not None:
        report['rom_sha256_context'] = digest_file(rom)
    logs = evidence.with_name(evidence.name + '.logs')
    temp = evidence.with_name(evidence.name + '.tmp')
    if logs.exists() or temp.exists():
        raise ValueError('evidence sidecar already exists')
    evidence.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / 'work').mkdir(parents=True, exist_ok=True)
    # Exclusive reservation prevents overwriting a prior receipt.
    with evidence.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2)
    logs.mkdir(exist_ok=False)
    def save():
        with temp.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2)
            stream.write('\n')
        temp.replace(evidence)
    try:
        for index, name in enumerate(entries):
            started = time.monotonic()
            log = logs / f'{index:04d}.log'
            child_dir = tempfile.TemporaryDirectory(prefix='isolated-child-', dir=ROOT / 'work')
            result_file = Path(child_dir.name) / 'result.json'
            with log.open('wb') as stream:
                proc = subprocess.Popen([sys.executable, str(ROOT / 'tools/run_tests.py'),
                                         '--strict', '--_result', str(result_file), name],
                                        cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
                try:
                    code, timed_out = proc.wait(timeout=timeout), False
                except subprocess.TimeoutExpired:
                    proc.kill()
                    try: proc.wait(timeout=5)
                    except subprocess.TimeoutExpired: pass
                    code, timed_out = None, True
                except BaseException:
                    proc.kill()
                    try: proc.wait(timeout=5)
                    except subprocess.TimeoutExpired: pass
                    child_dir.cleanup()
                    raise
            # Keep the first MB for diagnosis and prevent retained logs growing indefinitely.
            if log.stat().st_size > 1024 * 1024:
                with log.open('r+b') as stream:
                    stream.truncate(1024 * 1024)
            counts = json.loads(result_file.read_text(encoding='utf-8')) if result_file.exists() else {}
            child_dir.cleanup()
            row = {'entry': name, 'tests': counts.get('tests', 0), 'skips': counts.get('skips', 0),
                   'failures': counts.get('failures', 0), 'errors': counts.get('errors', 0),
                   'exit_code': code, 'timed_out': timed_out, 'log': str(log.relative_to(ROOT)),
                   'elapsed_seconds': round(time.monotonic() - started, 2),
                   'passed': code == 0 and counts.get('tests', 0) > 0 and not timed_out}
            report['results'].append(row)
            save()
            print(f"{name}: {'PASS' if row['passed'] else 'FAIL'} ({row['tests']} tests, {row['skips']} skips)", flush=True)
        report['source_unchanged'] = source_snapshot() == source
        report['status'] = 'complete'
    finally:
        report['tests'] = sum(r['tests'] for r in report['results'])
        report['skips'] = sum(r['skips'] for r in report['results'])
        report['passed'] = report['status'] == 'complete' and report.get('source_unchanged', False) and bool(entries) and all(r['passed'] for r in report['results'])
        save()
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('names', nargs='*', help='Optional test names, e.g. tests.test_doc_archive')
    parser.add_argument('--strict', action='store_true', help='Count missing private inputs as errors')
    parser.add_argument('-v', '--verbose', action='store_true')
    parser.add_argument('--isolated', action='store_true', help='Run each named or discovered module in a fresh strict process')
    parser.add_argument('--timeout', type=float, default=1200, help='Per-entry timeout in seconds (isolated mode)')
    parser.add_argument('--evidence', type=Path, help='JSON evidence output (required in isolated mode)')
    parser.add_argument('--rom', type=Path, help='Optional ROM digest as context, not test coverage')
    parser.add_argument('--_result', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.isolated:
        if not args.evidence: parser.error('--isolated requires --evidence')
        if not math.isfinite(args.timeout) or args.timeout <= 0: parser.error('--timeout must be finite and positive')
        return 0 if isolated(args.names, timeout=args.timeout, evidence=args.evidence, rom=args.rom)['passed'] else 1
    if args.evidence or args.rom: parser.error('--evidence and --rom require --isolated')
    result = run(args.names, strict=True if args.strict else None, verbosity=2 if args.verbose else 1)
    if args._result:
        result_path = args._result.resolve()
        if (result_path.name != 'result.json' or not result_path.parent.name.startswith('isolated-child-')
                or result_path.parent.parent != (ROOT / 'work').resolve()):
            parser.error('invalid isolated child result path')
        with result_path.open('x', encoding='utf-8') as stream:
            json.dump({'tests': result.testsRun, 'skips': len(result.skipped),
                       'failures': len(result.failures), 'errors': len(result.errors)}, stream)
    if result.private:
        detail = ', '.join(f'{count} {reason}' for reason, count in sorted(result.private.items()))
        print(f'Private inputs missing (counted as skips): {detail}. '
              'A full local setup or --strict counts them as errors.')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
