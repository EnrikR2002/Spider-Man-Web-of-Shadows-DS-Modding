import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import midnight_walk as walk
from tools import wos_tool as w


class QualificationTests(unittest.TestCase):
    def test_requires_explicit_rom_and_matching_sidecar_before_navigation(self):
        with tempfile.TemporaryDirectory() as temp:
            rom = Path(temp) / 'candidate.nds'
            rom.write_bytes(b'candidate')
            with patch.object(walk, 'routes', side_effect=AssertionError('navigated')):
                for args in (['all', '--qualify'], ['all', '--qualify', '--rom', str(rom)]):
                    with self.assertRaises(SystemExit):
                        walk.main(args)
                rom.with_suffix('.build.json').write_text(json.dumps({'output_rom_sha256': '0' * 64}))
                with self.assertRaises(SystemExit):
                    walk.main(['all', '--qualify', '--rom', str(rom)])

    def test_matching_sidecar_selects_renewal_navigator(self):
        from tools import chapter_renewal_lab
        with tempfile.TemporaryDirectory() as temp:
            rom = Path(temp) / 'candidate.nds'
            rom.write_bytes(b'candidate')
            rom.with_suffix('.build.json').write_text(json.dumps({'output_rom_sha256': w.sha256(b'candidate'), 'chapter_renewal': { 'enabled': True }}))
            with patch.object(chapter_renewal_lab, 'main', return_value={'passed': True}) as nav:
                self.assertEqual(walk.main(['all', '--qualify', '--rom', str(rom)]), 0)
                nav.assert_called_once()


if __name__ == '__main__':
    unittest.main()
