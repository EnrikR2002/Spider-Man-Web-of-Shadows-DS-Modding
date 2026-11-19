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


class RundownRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import struct
        from tests import test_hunter_kit as foundation
        from tools.crane_arm import assembled
        cls.f = foundation.Runtime()
        f = cls.f
        values = dict(STATE=f.state, OLD_TRANSITION=0x021b0000, OLD_HIT=0x021b0100,
                      OLD_THINK=0x021b0200, OLD_UPDATE=0x021b0300,
                      OLD_CONTACT=0x021b0400, OLD_ANIMATION=0x021b0500,
                      START_SCA=6020, RUN_SCA=6021, IMPACT_SCA=6022)
        source = rd.Path(rd.__file__).with_suffix('.s').read_text(encoding='utf-8')
        for key, value in values.items():
            source = source.replace(key, f'0x{value:08x}')
        names = ('steer', 'think', 'select_target', 'transition')
        code = assembled(source + '\n.word ' + ','.join(names), f.at)
        cls.entries = dict(zip(names, struct.unpack('<4I', code[-16:])))
        cls.code = code[:-16]
        cls.old_think = values['OLD_THINK']

    def fixture(self):
        f = self.f
        p = f.fixture(x=25)
        p.code(f.at, self.code)
        for address, value in ((f.stats+12, 1 << 20), (f.state, f.hero),
                (f.state+4, f.ctl), (f.state+8, 65), (f.state+16, 1),
                (f.state+20, 1), (f.state+24, 0), (f.state+12, f.enemy),
                (f.ctl+0x14, 44), (f.ctl+0x64, 0)):
            p.put(address, value)
        for i in range(12):
            p.put(0x02154c40 + 16*i, 0)
        return p

    def call(self, p, entry, arg0, arg1=0, stubs=None):
        f = self.f
        regs = [0]*16
        regs[0], regs[1], regs[13], regs[14], regs[15] = arg0, arg1, f.stack, f.end, self.entries[entry]
        return p.run(regs, 0x1f, {f.end, self.old_think}, stubs or {})[0][0]

    def test_accepted_heavy_stagger_stops_only_impact_recovery(self):
        f = self.f
        for native_state, phase, accepted, expected in ((44, 2, 1, 0),
                (44, 2, 0, 0x4000), (44, 1, 1, 0x4000),
                (2, 2, 1, 0x4000), (15, 2, 1, 1234)):
            with self.subTest(native_state=native_state, phase=phase, accepted=accepted):
                p = self.fixture()
                for address, value in ((f.state+20, phase), (f.state+28, f.enemy),
                        (f.state+56, accepted), (f.ctl+0x14, native_state),
                        (f.hero+0x18, 1234)):
                    p.put(address, value)
                self.call(p, 'steer', f.hero, stubs={0x02152c68: f.result(1)})
                self.assertEqual(p.get(f.hero+0x18), expected)

    def test_owner_lifecycle_clears_lease(self):
        f = self.f
        cases = ('valid', 'hurt', 'death', 'controller', 'room', 'form')
        for case in cases:
            with self.subTest(case=case):
                p = self.fixture()
                controller = f.ctl
                if case == 'hurt': p.put(f.ctl+0x14, 63)
                if case == 'death': p.put(f.ctl+0x14, 80)
                if case == 'controller': controller = f.ctl+0x100
                if case == 'room': p.put(f.stats, 66)
                if case == 'form': p.put(f.hero+0x34, 0)
                self.call(p, 'think', controller)
                self.assertEqual(p.get(f.state), f.hero if case == 'valid' else 0)
                self.assertEqual(p.get(f.state+20), 1 if case == 'valid' else 0)

    def test_target_fallback_bounds_and_transition_cap(self):
        f = self.f
        p = self.fixture()
        # Dead preferred, nearest valid forward, farther forward, behind, out of range.
        actors = (f.enemy, f.enemy+0x200, f.enemy+0x400, f.enemy+0x600, f.enemy+0x800)
        for i, (actor, x) in enumerate(zip(actors, (10, 12, 25, -5, 41))):
            motion = f.em + i*0x400
            p.put(0x02154c40+16*i, actor)
            p.put(actor+0x30, motion); p.put(actor+0x44, 0 if i == 0 else 100)
            p.put(motion, actor)
            for off, value in ((0x7c, x*4096), (0x80, 0), (0x160, 0), (0x164, 0)):
                p.put(motion+off, value)
        def live(probe, regs, flags):
            regs[0] = int(regs[0] in actors)
            return flags
        self.assertEqual(self.call(p, 'select_target', f.hero, actors[0], {0x02152c68: live}), actors[1])
        for actor in actors: p.put(actor+0x44, 0)
        self.assertEqual(self.call(p, 'select_target', f.hero, actors[0], {0x02152c68: live}), 0)
        stubs = {0x02152c5c: f.result(0), 0x020cff0c: f.result(1),
                 0x020cfc34: f.result(0), 0x02152c68: live}
        self.assertEqual(self.call(p, 'transition', f.ctl, stubs=stubs), 0x7fffffff)
        self.assertEqual(p.get(f.state+20), 2)
        p = self.fixture(); p.put(f.state+16, 2)
        self.assertEqual(self.call(p, 'transition', f.ctl, stubs=stubs), 0x7fffffff)
        self.assertEqual((p.get(f.state+16), p.get(f.state+20)), (2, 2))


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
        self.assertEqual(w.u32(new, kit.TABLE_POINTERS), kit.BASE + len(new) - 36)
        self.assertEqual(w.u32(new, kit.TABLE_POINTERS + 4), kit.BASE + len(new))
        self.assertEqual(w.u32(new, kit.ARENA_LOWER), kit.TARGET + len(new) - 36 - kit.SOURCE)
        self.assertEqual(w.u32(new, oscorp_resources.COUNT_OFFSET),
                         w.u32(old, oscorp_resources.COUNT_OFFSET) + len(art.NAMES))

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
        from tools import postpass_scope
        allowed = set(range(kit.TABLE_POINTERS, kit.TABLE_POINTERS+8)) | set(range(kit.ARENA_LOWER, kit.ARENA_LOWER+4))
        allowed.update(range(oscorp_resources.COUNT_OFFSET, oscorp_resources.COUNT_OFFSET+4))
        for site, _, _ in rd.HOOKS: allowed.update(range(site-kit.BASE, site-kit.BASE+4))
        postpass_scope.verify(old, new, allowed_offsets=allowed, payload=bytes(rd.STATE_BYTES) + code)
        self.assertEqual(rt['entry'] - rt['state'], rd.STATE_BYTES)
        self.assertEqual(new[end:new_end], bytes(rd.STATE_BYTES) + code +
                         bytes(new_end-end-rd.STATE_BYTES-len(code)))

    def test_profile_wiring_and_retained_candidate(self):
        import json
        from tools import release_info
        profile = release_info.PROFILE_INFO['tasm-v0.44.0']
        self.assertTrue(profile['rundown'])
        candidate = rd.ROOT / 'build/version-0.44.0-final/Versioned.nds'
        self.assertEqual(w.sha256(self.parent), rd.PARENT['rom_sha256'])
        self.assertEqual(candidate.read_bytes(), self.rom)
        metadata = json.loads(candidate.with_suffix('.build.json').read_text(encoding='utf-8'))
        log = metadata['rundown']
        self.assertEqual((log['parent_sha256'], log['rom_sha256'], log['arm9_sha256']),
                         (rd.PARENT['rom_sha256'], profile['rom_sha256'], profile['arm9_sha256']))
        self.assertEqual(metadata['output_rom_sha256'], profile['rom_sha256'])
        self.assertEqual(metadata['release_version'], profile['version'])

    def test_shop_row_unchanged(self):
        from tools import hunter_kit as h
        def row(rom):
            raw = arm(rom)
            at = kit.SOURCE + w.u32(raw, h.BLACK_POINTER) - kit.TARGET
            return raw[at:at+14*32]
        self.assertEqual(row(self.parent), row(self.rom))


if __name__ == '__main__':
    unittest.main()
