"""Isolated strict runner reports failures, timeouts, discovery, and safe receipts."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from tools import run_tests


class IsolatedRunnerTests(unittest.TestCase):
    def test_failure_timeout_and_private_logs(self):
        with tempfile.TemporaryDirectory(dir=run_tests.ROOT / 'work') as folder:
            evidence = Path(folder) / 'failure.json'
            report = run_tests.isolated(['tests.nonexistent_module'], timeout=10, evidence=evidence)
            self.assertFalse(report['passed'])
            row = report['results'][0]
            self.assertNotEqual(row['exit_code'], 0)
            self.assertEqual(json.loads(evidence.read_text())['status'], 'complete')
            self.assertEqual(report['selected_entries'], ['tests.nonexistent_module'])
            self.assertTrue(report['source_unchanged'])
            self.assertEqual(row['errors'], 1)
            self.assertIn('ImportError', (run_tests.ROOT / row['log']).read_text())
            report = run_tests.isolated(['tests.test_dev_tools'], timeout=0.001, evidence=Path(folder) / 'timeout.json')
            self.assertTrue(report['results'][0]['timed_out'])
            self.assertFalse(report['passed'])
            with self.assertRaises(ValueError):
                run_tests.isolated(['tests.test_dev_tools'], evidence=evidence)
        with self.assertRaises(ValueError):
            run_tests.isolated(['tests.test_dev_tools'], evidence=run_tests.ROOT / 'reference/unsafe.json')
        with self.assertRaises(ValueError):
            run_tests.isolated(['tests.test_dev_tools'], evidence=run_tests.ROOT / 'work/emulator/Battery/unsafe.json')
        with self.assertRaises(ValueError):
            run_tests.isolated(['tests.test_dev_tools'], evidence=run_tests.ROOT / 'work/unsafe.sav')
        with self.assertRaises(ValueError):
            run_tests.isolated(['tests.test_dev_tools'], evidence=run_tests.ROOT / 'work/save-backups/unsafe.json')
        with self.assertRaises(ValueError):
            run_tests.isolated(['tests.test_dev_tools'], evidence=run_tests.ROOT / 'build/releases/unsafe.json')

    def test_discovery_and_empty_run(self):
        with tempfile.TemporaryDirectory(dir=run_tests.ROOT / 'work') as folder:
            class FakeProcess:
                def __init__(self, args, **kwargs):
                    import io
                    self.stdout = io.BytesIO(b'')
                    Path(args[args.index('--_result') + 1]).write_text(json.dumps({'tests': 1}))
                def wait(self, timeout=None): return 0
            with mock.patch.object(Path, 'glob', return_value=[Path('test_z.py'), Path('test_a.py')]), \
                 mock.patch.object(run_tests.subprocess, 'Popen', FakeProcess):
                # Preserve git calls, which use subprocess.run/Popen.
                with mock.patch.object(run_tests.subprocess, 'run', side_effect=lambda *a, **k: mock.Mock(stdout=(b'HEAD' if 'rev-parse' in a[0] else b''))):
                    report = run_tests.isolated(evidence=Path(folder) / 'discovery.json')
            self.assertEqual([r['entry'] for r in report['results']], ['tests.test_a', 'tests.test_z'])
            self.assertEqual(report['tests'], 2)
            self.assertTrue(report['passed'])
            with mock.patch.object(Path, 'glob', return_value=[]):
                report = run_tests.isolated(evidence=Path(folder) / 'empty.json')
            self.assertFalse(report['passed'])
            self.assertEqual(report['tests'], 0)
