"""Structural contracts for the private Rundown post-pass."""
import unittest
from tools import oscorp_resources, rundown as rd, rundown_art as art, spider2099, tasm_kit as kit, wos_tool as w
from tools.crane_row import branch
from tools.qol_suits_menu import decode_grown, slot_count


def arm(rom):
    h = w.parse_header(rom)
    return rom[h['arm9_offset']:h['arm9_offset'] + h['arm9_size']]


class PureContract(unittest.TestCase):
    def test_parent_and_release(self):
        with self.assertRaisesRegex(ValueError, 'exact v0.43.0'):
            rd.apply_rom(b'not the parent')
        self.assertEqual(set(rd.TEXT), {50, 74, 204, 205, 206})
        self.assertIn(rd.VERSION, rd.TEXT[50])
        self.assertIn(rd.VERSION, rd.TEXT[74])
        self.assertEqual(len(rd.HOOKS), len({site for site, _, _ in rd.HOOKS}))


@unittest.skipUnless(rd.PARENT_PATH.exists(), 'private parent ROM missing')
class PrivateContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = rd.PARENT_PATH.read_bytes()
        cls.rom, cls.report = rd.apply_rom(cls.parent)

    def test_resources_and_localized_slots(self):
        names, old = spider2099.resources(self.parent)
        names2, new = spider2099.resources(self.rom)
        self.assertEqual(names2, names + list(art.NAMES))
        self.assertEqual({n for n, a, b in zip(names, old, new) if a != b},
                         {'American.strings', 'English.strings', 'GlobFiles.txt'})
        table = names.index('GlobFiles.txt')
        self.assertEqual(new[table][:len(old[table])], old[table])
        from tools.sca import Sca
        for name, clip in zip(art.NAMES, art.CLIPS):
            sca = Sca.parse(new[names2.index(name)])
            self.assertEqual((sca.frame_count, sca.joint_count), (clip.samples, 37))
            self.assertEqual(sca.to_bytes(), new[names2.index(name)])
        for name in ('American.strings', 'English.strings'):
            a, b = old[names.index(name)], new[names.index(name)]
            self.assertEqual(slot_count(a), slot_count(b))
            for i in range(slot_count(a)):
                self.assertEqual(decode_grown(b, i), rd.TEXT.get(i, decode_grown(a, i)), (name, i))

    def test_other_nitrofs_files_unchanged(self):
        old = {e['name']: self.parent[e['start']:e['end']] for e in w.nitrofs_entries(self.parent)}
        new = {e['name']: self.rom[e['start']:e['end']] for e in w.nitrofs_entries(self.rom)}
        self.assertEqual(old.keys(), new.keys())
        for name in old.keys() - {'Glob.bin'}:
            self.assertEqual(old[name], new[name], name)

    def test_exact_kit_and_existing_scope(self):
        old, new = arm(self.parent), arm(self.rom)
        self.assertEqual(old[kit.SOURCE:kit.SOURCE + kit.RESERVE],
                         new[kit.SOURCE:kit.SOURCE + kit.RESERVE])
        end, new_end = len(old)-36, len(new)-36
        rd.verify_arm_scope(old, new, new[end:new_end])
        allowed = set(range(kit.TABLE_POINTERS, kit.TABLE_POINTERS+8)) | set(range(kit.ARENA_LOWER, kit.ARENA_LOWER+4))
        allowed.update(range(oscorp_resources.COUNT_OFFSET, oscorp_resources.COUNT_OFFSET+4))
        for i, (site, expected, link) in enumerate(rd.HOOKS):
            self.assertEqual(w.u32(old, site-kit.BASE), expected)
            self.assertEqual(w.u32(new, site-kit.BASE), branch(site, self.report['runtime']['entry'] + 4*i, link=link))
            allowed.update(range(site-kit.BASE, site-kit.BASE+4))
        self.assertFalse({i for i in range(end) if old[i] != new[i]} - allowed)

    def test_scope_guards_detect_corruption(self):
        old, good = arm(self.parent), arm(self.rom)
        end, new_end = len(old)-36, len(good)-36
        data = good[end:new_end]
        for offset, pattern in ((0x100, 'existing ARM9'), (end+4, 'code block'), (new_end, 'trailer')):
            damaged = bytearray(good)
            damaged[offset] ^= 1
            with self.assertRaisesRegex(ValueError, pattern):
                rd.verify_arm_scope(old, damaged, data)

    def test_autoload_contains_only_state_and_assembled_runtime(self):
        from tools.crane_arm import assembled
        old, new = arm(self.parent), arm(self.rom)
        end, new_end = len(old)-36, len(new)-36
        rt = self.report['runtime']
        source = rd.Path(rd.__file__).with_suffix('.s').read_text(encoding='utf-8')
        for key, value in rt['values'].items():
            source = source.replace(key, f'0x{value:08x}')
        code = assembled(source, rt['entry'])
        self.assertEqual(rt['entry'] - rt['state'], rd.STATE_BYTES)
        self.assertEqual(new[end:new_end], bytes(rd.STATE_BYTES) + code +
                         bytes(new_end-end-rd.STATE_BYTES-len(code)))

    def test_shop_row_unchanged(self):
        from tools import hunter_kit as h
        def row(rom):
            raw = arm(rom)
            at = kit.SOURCE + w.u32(raw, h.BLACK_POINTER) - kit.TARGET
            return raw[at:at+14*32]
        self.assertEqual(row(self.parent), row(self.rom))


if __name__ == '__main__':
    unittest.main()
