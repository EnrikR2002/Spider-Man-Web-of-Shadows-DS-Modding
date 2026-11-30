"""Scoped native node9/10 resource selection and ARM ABI for Talon Line."""
from pathlib import Path
import unittest

from tests.arm_runtime import ArmProbe
from tools.crane_arm import assembled


class Runtime(unittest.TestCase):
    at, routes = 0x021a1000, 0x021a0000
    hero, motion, ctl, stats = 0x02200000, 0x02201000, 0x02202000, 0x02203000
    stack, old = 0x023f0000, 0x021b0000

    @classmethod
    def setUpClass(cls):
        text = Path('tools/talon_line.s').read_text(encoding='ascii')
        for name, value in {'ROUTES': cls.routes, 'OLD_ANIMATION': cls.old, 'OLD_CONTACT': 0x021b0100, 'HOOK_KIND': 0x1c, 'STATE': 0x021a0080, 'OLD_THINK': 0x021b0200}.items():
            text = text.replace(name, f'0x{value:08x}')
        cls.code = assembled(text, cls.at)

    def fixture(self, node=9, action=66, form=1, owned=True, state=46):
        p = ArmProbe()
        p.code(self.at, self.code)
        for i in range(4): p.put(0x021a0080+4*i,0)
        for at, value in ((self.hero, 0x0212e3f0), (self.hero+0x30, self.motion),
            (self.hero+0x34, form), (self.hero+0xe8, self.stats),
            (self.stats-12, 65), (self.stats, 1 << 23 if owned else 0), (self.motion, self.hero),
            (self.motion+0x258, action), (self.motion+0x1f8, self.ctl),
            (self.ctl, 0x021352a4), (self.ctl+0x44, self.hero),
            (self.ctl+0x14, state), (self.ctl+0x80, node)):
            p.put(at, value)
        for i in range(6): p.put(self.routes+4*i, 6000+i)
        for off in (0x2c, 0x38, 0x3c): p.put(self.stack+off, 12)
        return p

    def route(self, p, present=1):
        regs = list(range(100, 116))
        regs[0], regs[4], regs[13:16] = present, self.motion, [self.stack, 0x03000000, self.at]
        out, flags, pc = p.run(regs, 0xa000001f, {self.old}, {})
        self.assertEqual(out[:15], regs[:15])
        self.assertEqual(flags, 0xa000001f)
        self.assertEqual(pc, self.old)
        return [p.get(self.stack+off) for off in (0x2c, 0x38, 0x3c)]

    def test_owned_black_late_nodes_route_triplets(self):
        self.assertEqual(self.route(self.fixture()), [6000,6001,6002])
        self.assertEqual(self.route(self.fixture(node=10, action=67)), [6003,6004,6005])

    def test_native_neighbors_and_failed_lookup_are_untouched(self):
        cases = ({'form':0}, {'owned':False}, {'state':63}, {'node':7,'action':64},
                 {'node':8,'action':65}, {'node':9,'action':67}, {'node':10,'action':66})
        for case in cases:
            with self.subTest(case=case): self.assertEqual(self.route(self.fixture(**case)), [12]*3)
        self.assertEqual(self.route(self.fixture(), present=0), [12]*3)

    def test_broken_ownership_links_are_untouched(self):
        for at, value in ((self.hero,0), (self.motion,self.hero+4),
                          (self.hero+0x30,self.motion+4), (self.hero+0xe8,0),
                          (self.ctl,0), (self.ctl+0x44,self.hero+4)):
            with self.subTest(at=at):
                p=self.fixture(); p.put(self.hero+4, 0); p.put(at,value)
                self.assertEqual(self.route(p), [12]*3)

    def test_late_neutral_is_continuation_early_is_native_repeat(self):
        for clock, expected_gate in ((7,0x020b54cc),(12,0x020b572c)):
            with self.subTest(clock=clock):
                p=self.fixture();p.put(self.motion+0x254,66);p.put(self.motion+0x258,99);p.put(self.motion+0x178,clock)
                p.put(0x02145a48,0);p.put(0x02145a4a,0);p.put(0x02145a4e,0x800)
                regs=list(range(16));regs[0]=self.ctl
                regs[13:16]=[self.stack,0x03000000,self.at+8]
                out,flags,_=p.run(regs,0xa000001f,{0x021b0200},{})
                self.assertEqual(out[:15],regs[:15]);self.assertEqual(flags,0xa000001f)
                regs=list(range(16));regs[5],regs[8]=1,self.ctl
                regs[13:16]=[self.stack,0x03000000,self.at+12]
                out,_,pc=p.run(regs,0x1f,{0x020b54cc,0x020b572c},{})
                self.assertEqual(pc,expected_gate)
                self.assertEqual(out[:15],regs[:15])

    def test_repeat_token_clears_on_interruption_and_direction_is_native(self):
        for state,held in ((63,0),(46,0x20)):
            p=self.fixture(state=state);p.put(self.motion+0x254,66);p.put(self.motion+0x258,99);p.put(self.motion+0x178,12)
            p.put(0x02145a48,0);p.put(0x02145a4a,held);p.put(0x02145a4e,0x800)
            p.put(0x021a0080+12,2)
            regs=list(range(16));regs[0]=self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+8]
            p.run(regs,0x1f,{0x021b0200},{})
            if state==63:self.assertEqual(p.get(0x021a0080+12),0)
            # A directional press must not be newly classified as late.
            if held:self.assertEqual(p.get(0x021a0080+12),0)

    def test_contact_hook_leaves_unrelated_contacts_and_routes_untouched(self):
        info, cell, old = 0x02210000, 0x02212000, 0x021b2000
        cases = (({},0x1c,True), ({'node':9,'action':66},0x1c,False),
                 ({'form':0},0x1c,False), ({'owned':False},0x1c,False),
                 ({},4,False), ({'state':63},0x1c,False))
        for changes,kind,wrap in cases:
            with self.subTest(changes=changes,kind=kind):
                kw={'node':10,'action':67};kw.update(changes)
                p=self.fixture(**kw);p.put(self.motion+0x254,kw['action']);p.put(self.motion+0x258,99);p.put(info,kind);p.put(cell,self.hero)
                regs=list(range(16));regs[2:5]=[cell,info,old]
                regs[13:16]=[self.stack,0x03000000,self.at+4]
                out,flags,pc=p.run(regs,0xa000001f,{0x021b0100},{})
                self.assertEqual(out[:4],regs[:4])
                self.assertEqual(flags,0xa000001f)
                self.assertEqual(pc,0x021b0100)
                self.assertEqual(out[4]!=old,wrap)

    def test_receiver_drag_requires_live_grounded_known_light_and_isolated_info(self):
        # Native dispatcher hook receives a stack/main-RAM actor cell and info.
        for live, config, floor, expected in ((True,0x02137840,4096,0x26),
                (True,0x0215a430,4096,0x26), (False,0x02137840,4096,0x1c),
                (True,0x0215a52c,4096,0x1c), (True,0x02137840,0,0x1c)):
            with self.subTest(live=live, config=config, floor=floor):
                p=self.fixture(node=10,action=67);p.put(self.motion+0x254,67);p.put(self.motion+0x258,99)
                info, nested, cell = 0x02210000, 0x02211000, 0x02212000
                victim, vmotion, vtable = 0x02220000, 0x02221000, 0x02222000
                result, receiver = 0x02223000, 0x021b1000
                for i in range(16): p.put(info+4*i, 42)
                for i in range(8): p.put(nested+4*i, 43)
                for a,v in ((info,0x1c),(info+16,nested),(nested+20,0x1c),(cell,self.hero),
                    (victim,0x021301d0),(victim+8,vtable),(vtable+0x40,receiver),
                    (victim+0x30,vmotion),(victim+0x40,config),(victim+0x44,100),
                    (vmotion,victim),(vmotion+0x2ac,floor)):
                    p.put(a,v)
                regs=list(range(16)); regs[2:5]=[cell,info,0x021b2000]
                regs[13:16]=[self.stack,0x03000000,self.at+4]
                out,flags,_=p.run(regs,0xa000001f,{0x021b0100},{})
                self.assertNotEqual(out[4],0x021b2000)
                self.assertEqual(flags,0xa000001f)
                wrapper=out[4]
                p.put(self.stack,0x1000)
                seen=[]
                def fresh(q,r,c):
                    r[0]=int(live and r[0]==victim)
                    return c
                def native(q,r,c):
                    seen.append((q.get(r[3]),q.get(q.get(r[3]+16)+20),q.get(r[13])))
                    return c
                regs=list(range(100,116)); regs[:4]=[result,victim+8,cell,info]
                regs[13:]=[self.stack,0x03000000,wrapper]
                out,_,_=p.run(regs,0x1f,{0x03000000},{0x02152c68:fresh,receiver:native})
                self.assertEqual(seen,[(expected,expected,0x1000)])
                self.assertEqual((p.get(info),p.get(info+16),p.get(nested+20)),(0x1c,nested,0x1c))
                self.assertEqual(out[4:12],regs[4:12])
                self.assertEqual(out[13],self.stack)


if __name__ == '__main__':
    unittest.main()
