"""Contract checks for the private Pursuit post-pass."""
import unittest

from tools import relentless_pursuit as rp, spider2099, tasm_kit as kit, wos_tool as w


class PureContract(unittest.TestCase):
    def test_release_text_and_ownership(self):
        self.assertIn(rp.VERSION, rp.TEXT[50])
        self.assertIn(rp.VERSION, rp.TEXT[74])
        self.assertIn('Relentless Pursuit', rp.TEXT[219])
        self.assertIn('Relentless Pursuit', rp.TEXT[224])
        self.assertNotIn('coil', ' '.join(rp.TEXT.values()).lower())

    def test_other_parent_rejected(self):
        with self.assertRaisesRegex(ValueError, 'exact v0.42.0'):
            rp.apply_rom(b'not the published parent')

    def test_hook_sites_are_unique(self):
        sites = [s for s, _ in rp.HOOKS] + [s for s, _, _ in rp.RESTORE]
        self.assertEqual(len(sites), len(set(sites)))


@unittest.skipUnless(rp.PARENT_PATH.exists(), 'private parent ROM missing')
class PrivateRomContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = rp.PARENT_PATH.read_bytes()
        cls.rom, cls.report = rp.apply_rom(cls.parent)

    def test_resource_scope(self):
        names, old = spider2099.resources(self.parent)
        names2, new = spider2099.resources(self.rom)
        self.assertEqual(names, names2)
        changed = {name for name, a, b in zip(names, old, new) if a != b}
        self.assertEqual(changed, {'American.strings', 'English.strings'})

    def test_exact_kit_reserve(self):
        def arm(rom):
            h = w.parse_header(rom)
            return rom[h['arm9_offset']:h['arm9_offset']+h['arm9_size']]
        old, new = arm(self.parent), arm(self.rom)
        self.assertEqual(old[kit.SOURCE:kit.SOURCE+kit.RESERVE],
                         new[kit.SOURCE:kit.SOURCE+kit.RESERVE])

    def test_arm9_changes_are_confined_to_hook_words_and_allocator(self):
        def arm(rom):
            h = w.parse_header(rom)
            return rom[h['arm9_offset']:h['arm9_offset']+h['arm9_size']]
        old, new = arm(self.parent), arm(self.rom)
        end = len(old) - 36
        allowed = set()
        for site, _ in rp.HOOKS:
            allowed.update(range(site-kit.BASE, site-kit.BASE+4))
        for site, _, _ in rp.RESTORE:
            allowed.update(range(site-kit.BASE, site-kit.BASE+4))
        allowed.update(range(kit.TABLE_POINTERS, kit.TABLE_POINTERS+8))
        allowed.update(range(kit.ARENA_LOWER, kit.ARENA_LOWER+4))
        changed = {i for i in range(end) if old[i] != new[i]}
        self.assertFalse(changed - allowed, sorted(changed - allowed)[:10])
        self.assertGreater(len(new), len(old))
        from tools.crane_row import branch
        for i, (site, expected) in enumerate(rp.HOOKS):
            self.assertEqual(w.u32(old, site-kit.BASE), expected)
            self.assertEqual(w.u32(new, site-kit.BASE), branch(site, self.report['runtime']['entry'] + 4*i))
        for site, previous, restored in rp.RESTORE:
            self.assertEqual(w.u32(old, site-kit.BASE), previous)
            self.assertEqual(w.u32(new, site-kit.BASE), restored)
        self.assertEqual(w.u32(new, kit.TABLE_POINTERS), kit.BASE + len(new) - 36)
        self.assertEqual(w.u32(new, kit.TABLE_POINTERS + 4), kit.BASE + len(new))
        self.assertEqual(w.u32(new, kit.ARENA_LOWER), kit.TARGET + len(new) - 36 - kit.SOURCE)

    def test_autoload_boundary_preserves_old_trailer_and_padding(self):
        import struct
        from tools.crane_arm import assembled
        def arm(rom):
            h = w.parse_header(rom)
            return rom[h['arm9_offset']:h['arm9_offset']+h['arm9_size']]
        old, new = arm(self.parent), arm(self.rom)
        old_end, new_end = len(old)-36, len(new)-36
        growth = new_end-old_end
        self.assertGreater(growth, 0)
        self.assertEqual(growth % 0x1000, 0)
        self.assertEqual(old[old_end:old_end+24], new[new_end:new_end+24])
        old_table = struct.unpack_from('<3I', old, old_end+24)
        new_table = struct.unpack_from('<3I', new, new_end+24)
        self.assertEqual(new_table, (old_table[0], old_table[1]+growth, old_table[2]))
        runtime = self.report['runtime']
        state, start = runtime['state'], runtime['entry']
        self.assertEqual(start-state, 36)
        source = rp.Path(rp.__file__).with_suffix('.s').read_text(encoding='utf-8')
        source = source.replace('STATE', f'0x{state:08x}').replace(
            'OLD_THINK', f'0x{rp.target(0x020b4888, rp.OLD_THINK_WORD):08x}')
        code = assembled(source, start)
        from tools import postpass_scope
        allowed = set(range(kit.TABLE_POINTERS, kit.TABLE_POINTERS+8)) | set(range(kit.ARENA_LOWER, kit.ARENA_LOWER+4))
        for site, _ in rp.HOOKS: allowed.update(range(site-kit.BASE, site-kit.BASE+4))
        for site, _, _ in rp.RESTORE: allowed.update(range(site-kit.BASE, site-kit.BASE+4))
        postpass_scope.verify(old, new, allowed_offsets=allowed, payload=bytes(36) + code)
        self.assertEqual(new[old_end:old_end+36], bytes(36))
        self.assertEqual(new[old_end+36:old_end+36+len(code)], code)
        self.assertEqual(new[old_end+36+len(code):new_end],
                         bytes(growth-36-len(code)))

    def test_scope_guard_rejects_unlisted_and_appended_corruption(self):
        def arm(rom):
            h = w.parse_header(rom)
            return rom[h['arm9_offset']:h['arm9_offset']+h['arm9_size']]
        old, good = arm(self.parent), arm(self.rom)
        end, new_end = len(old)-36, len(good)-36
        data = good[end:new_end]
        damaged = bytearray(good)
        damaged[0x100] ^= 1
        with self.assertRaisesRegex(ValueError, 'existing ARM9'):
            rp.verify_arm_scope(old, damaged, data)
        damaged = bytearray(good)
        damaged[end+40] ^= 1
        with self.assertRaisesRegex(ValueError, 'code block'):
            rp.verify_arm_scope(old, damaged, data)
        damaged = bytearray(good)
        damaged[new_end] ^= 1
        with self.assertRaisesRegex(ValueError, 'trailer'):
            rp.verify_arm_scope(old, damaged, data)

    def test_profile_wiring_and_retained_candidate(self):
        import json
        from tools import release_info
        profile = release_info.PROFILE_INFO['tasm-v0.43.0']
        self.assertTrue(profile['relentless_pursuit'])
        candidate = rp.ROOT / 'build/version-0.43.0-final/Versioned.nds'
        self.assertEqual(w.sha256(self.parent), rp.PARENT['rom_sha256'])
        self.assertEqual(candidate.read_bytes(), self.rom)
        metadata = json.loads(candidate.with_suffix('.build.json').read_text(encoding='utf-8'))
        log = metadata['relentless_pursuit']
        self.assertEqual((log['parent_sha256'], log['rom_sha256'], log['arm9_sha256']),
                         (rp.PARENT['rom_sha256'], profile['rom_sha256'], profile['arm9_sha256']))
        self.assertEqual(metadata['output_rom_sha256'], profile['rom_sha256'])
        self.assertEqual(metadata['release_version'], profile['version'])

    def test_existing_purchase_rows_and_dependency_are_byte_exact(self):
        from tools import hunter_kit as h, hunter_kit_lab
        def table(rom):
            header = w.parse_header(rom)
            arm = rom[header['arm9_offset']:header['arm9_offset']+header['arm9_size']]
            offset = kit.SOURCE+w.u32(arm, h.BLACK_POINTER)-kit.TARGET+5*32
            return arm[offset:offset+64]
        self.assertEqual(table(self.parent), table(self.rom))
        self.assertEqual(hunter_kit_lab.shop_price(self.rom, 5, 25), 225)
        self.assertEqual(hunter_kit_lab.shop_price(self.rom, 6, 26), 125)

    def test_pounce_chains_removed(self):
        h = w.parse_header(self.rom)
        arm = self.rom[h['arm9_offset']:h['arm9_offset']+h['arm9_size']]
        for site, _, predecessor in rp.RESTORE:
            self.assertEqual(w.u32(arm, site-kit.BASE), predecessor)


class ReceiverABI(unittest.TestCase):
    at, state = 0x021a0100, 0x021a0000
    hero, motion, ctl, stats = 0x02200000, 0x02202000, 0x02201000, 0x02203000
    sp = 0x023f0000

    @classmethod
    def setUpClass(cls):
        from tools.crane_arm import assembled
        source = rp.Path(rp.__file__).with_suffix('.s').read_text(encoding='utf-8')
        source = source.replace('STATE', f'0x{cls.state:08x}').replace('OLD_THINK', '0x02177a40')
        cls.code = assembled(source, cls.at)

    def fixture(self):
        from tests.arm_runtime import ArmProbe
        p = ArmProbe()
        p.code(self.at, self.code)
        for off in range(0, 36, 4):
            p.put(self.state+off, 0)
        for at, value in ((self.hero, 0x0212e3f0), (self.hero+0x34, 1),
                (self.hero+0x30, self.motion), (self.hero+0xe8, self.stats+12),
                (self.stats, 65), (self.stats+12, 1<<25),
                (self.motion, self.hero), (self.motion+0x1f8, self.ctl),
                (self.motion+0x258, 63), (self.ctl, 0x021352a4),
                (self.ctl+0x44, self.hero), (self.ctl+0x14, 46),
                (self.ctl+0x80, 6), (0x0211bb70+6*16, 63),
                (self.sp+8, self.hero)):
            p.put(at, value)
        return p

    def hit(self, p, result):
        p.put(self.sp+0x54, result)
        regs = list(range(16))
        regs[13], regs[14], regs[15] = self.sp, 0x03000000, self.at+8
        before = list(regs)
        out, flags, _ = p.run(regs, 0xa000001f, {0x02167844})
        self.assertEqual(out[:15], before[:15])
        self.assertEqual(flags, 0xa000001f)
        return p.get(self.state+20)

    def test_only_taken_result_arms(self):
        self.assertEqual(self.hit(self.fixture(), 4), 1)
        for result in (0, 1, 2, 3):
            self.assertEqual(self.hit(self.fixture(), result), 0)

    def test_owner_form_state_and_current_action_gate(self):
        for address, value in ((self.hero+0x34, 0), (self.stats+12, 0),
                (self.ctl+0x14, 19), (self.ctl+0x80, 4),
                (self.ctl+0x44, 0x02209900), (self.motion, 0x02209900),
                (self.motion+0x258, 99)):
            with self.subTest(address=address):
                p = self.fixture()
                p.put(address, value)
                self.assertEqual(self.hit(p, 4), 0)

    def think(self, p, ctl=None, stubs=None):
        regs = list(range(16))
        regs[0], regs[13], regs[14], regs[15] = ctl or self.ctl, self.sp, 0x03000000, self.at+4
        before = list(regs)
        out, flags, _ = p.run(regs, 0xa000001f, {0x02177a40}, stubs or {})
        self.assertEqual(out[:15], before[:15])
        self.assertEqual(flags, 0xa000001f)

    def armed(self, p, phase=3, fresh=0):
        for off, value in ((0, self.hero), (4, self.motion), (8, self.ctl),
                           (12, 65), (16, 6), (20, phase), (24, 0),
                           (28, fresh), (32, 0)):
            p.put(self.state+off, value)

    def test_changed_owner_motion_or_room_clears_without_queue_access(self):
        for address, value in ((self.state, 0x02312340),
                               (self.hero+0x30, self.motion+4), (self.stats, 66)):
            with self.subTest(address=address):
                p = self.fixture()
                self.armed(p, fresh=1)
                p.put(address, value)
                self.think(p)
                self.assertEqual(p.get(self.state+20), 0)

    def test_hurt_clears_and_discards_buffer(self):
        p = self.fixture()
        self.armed(p, fresh=1)
        p.put(self.ctl+0x14, 63)
        def no_queued_y(probe, regs, flags):
            regs[0] = 0
            return flags
        self.think(p, stubs={0x020cff0c: no_queued_y})
        self.assertEqual(p.get(self.state+20), 0)

    def test_grounded_state55_enters_eligible_evade(self):
        p = self.fixture()
        self.armed(p, phase=2)
        p.put(self.ctl+0x14, 55)
        p.put(self.ctl+0x18, 46)
        p.put(0x02145a48+4, 0)
        self.think(p)
        self.assertEqual(p.get(self.state+20), 3)

    def attack(self, p, direction=8, fresh=1, node=6):
        self.armed(p, fresh=fresh)
        p.put(self.state+16, node)
        p.put(0x02204004, direction)
        p.put(0x0211bb74+node*16, 7 if node == 6 else 0)
        regs = list(range(16))
        regs[1], regs[8], regs[13], regs[14], regs[15] = 0x02204000, self.ctl, self.sp, 0x03000000, self.at+20
        out, flags, pc = p.run(regs, 0xa000001f, {0x020b6a68, 0x02155440})
        self.assertEqual(flags, 0xa000001f)
        return out, pc

    def test_neutral_fresh_attack_restores_node_or_starts_terminal_fresh(self):
        for node, expected in ((6, 6), (8, 0)):
            p = self.fixture()
            _, pc = self.attack(p, node=node)
            self.assertEqual(pc, 0x020b6a68)
            self.assertEqual(p.get(self.ctl+0x80), expected)
            self.assertEqual(p.memory[self.ctl+0x90], 10)
            self.assertEqual(p.get(self.state+20), 4)
        for direction, fresh in ((2, 1), (4, 1), (8, 0)):
            p = self.fixture()
            _, pc = self.attack(p, direction=direction, fresh=fresh)
            self.assertEqual(pc, 0x02155440)
            self.assertEqual(p.get(self.state+20), 3)

    def test_evade_time_never_uses_pause_branch(self):
        for entry, stop in ((24, 0x020c3124), (28, 0x020c31c0)):
            p = self.fixture()
            self.armed(p, phase=4)
            p.put(0x0211bb74+6*16, 7)
            p.put(0x0211bb78+6*16, 9)
            regs = list(range(16))
            regs[0], regs[1], regs[7] = 0x0211bb78, 6, self.ctl
            regs[13], regs[14], regs[15] = self.sp, 0x03000000, self.at+entry
            out, flags, _ = p.run(regs, 0xa000001f, {stop})
            self.assertEqual(out[0], 7)
            self.assertEqual(flags, 0xa000001f)


if __name__ == '__main__':
    unittest.main()
