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
        for name, value in {'ROUTES': cls.routes, 'OLD_ANIMATION': cls.old, 'OLD_CONTACT': 0x021b0100, 'HOOK_KIND': 0x1c, 'STATE': 0x021a0080, 'OLD_THINK': 0x021b0200, 'OLD_UPDATE': 0x021b0300, 'OLD_HIT': 0x021b0400}.items():
            text = text.replace(name, f'0x{value:08x}')
        cls.code = assembled(text, cls.at)

    def fixture(self, node=9, action=66, form=1, owned=True, state=46):
        p = ArmProbe()
        p.code(self.at, self.code)
        for i in range(28): p.put(0x021a0080+4*i,0)
        for at, value in ((self.hero, 0x0212e3f0), (self.hero+0x30, self.motion),
            (self.hero+0x34, form), (self.hero+0xe8, self.stats),
            (self.stats-12, 65), (self.stats, 1 << 23 if owned else 0), (self.motion, self.hero),
            (self.motion+0x258, action), (self.motion+0x1f8, self.ctl),
            (self.ctl, 0x021352a4), (self.ctl+0x44, self.hero),
            (self.ctl+0x14, state), (self.ctl+0x2c, 0), (self.ctl+0x80, node), (self.ctl+0x90, 10)):
            p.put(at, value)
        for i in range(12): p.put(self.routes+4*i, 6000+i)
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
                p=self.fixture(); p.put(self.hero+4, 0); p.put(self.motion+4,0); p.put(at,value)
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

    def test_rear_route_requires_owned_live_node9_and_actual_native_back_decision(self):
        p=self.fixture();p.put(self.motion+0x254,66)
        p.put(0x02145a48,0);p.put(0x02145a4a,0);p.put(0x02145a4e,0)
        def think():
            regs=list(range(16));regs[0]=self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+8]
            p.run(regs,0x1f,{0x021b0200},{})
        think();self.assertEqual(p.get(0x021a0080+52),1)
        p.put(self.ctl+0x14,0);think();self.assertEqual(p.get(0x021a0080+52),1)
        regs=list(range(16));regs[8]=self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+20]
        out,flags,pc=p.run(regs,0xa000001f,{0x020b6bc8},{})
        self.assertEqual(out[:13],regs[:13]);self.assertEqual(out[13],self.stack+0x30)
        self.assertEqual((flags,pc),(0xa000001f,0x020b6bc8));self.assertEqual(p.get(0x021a0080+52),2)
        p.put(self.ctl+0x14,47);p.put(self.motion+0x258,5)
        self.assertEqual(self.route(p),[6006,6007,6008])
        p.put(self.ctl+0x14,53);think();self.assertEqual(p.get(0x021a0080+52),0)
        for off in (0x2c,0x38,0x3c):p.put(self.stack+off,12)
        self.assertEqual(self.route(p),[12,12,12])

    def test_rear_origin_excludes_unowned_red_expired_or_dodge(self):
        for changes in ({'owned':False},{'form':0},{'node':7,'action':64}):
            p=self.fixture(**changes);p.put(self.motion+0x254,changes.get('action',66))
            p.put(0x02145a48,0);p.put(0x02145a4a,0);p.put(0x02145a4e,0)
            regs=list(range(16));regs[0]=self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+8]
            p.run(regs,0x1f,{0x021b0200},{})
            self.assertEqual(p.get(0x021a0080+52),0)
        for state,timer in ((53,10),(0,0),(63,10)):
            p=self.fixture(state=state);p.put(self.ctl+0x90,timer)
            p.put(0x021a0080+40,self.hero);p.put(0x021a0080+44,self.ctl)
            p.put(0x021a0080+48,65);p.put(0x021a0080+52,1)
            regs=list(range(16));regs[0]=self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+8]
            p.run(regs,0x1f,{0x021b0200},{})
            self.assertEqual(p.get(0x021a0080+52),0)

    def test_rear_kind_is_hooked_only_for_owned_confirmed_state47(self):
        for owned,phase,state,kind,expected in ((True,2,47,19,True),
                (False,2,47,19,False),(True,1,47,19,False),
                (True,2,46,19,False),(True,2,47,0x1c,False)):
            with self.subTest(owned=owned,phase=phase,state=state,kind=kind):
                p=self.fixture(state=state,owned=owned);p.put(self.motion+0x254,5)
                p.put(self.motion+0x258,99);p.put(0x02210000,kind);p.put(0x027ef000,self.hero)
                for a,v in ((0x021a0080+40,self.hero),(0x021a0080+44,self.ctl),
                            (0x021a0080+48,65),(0x021a0080+52,phase)):p.put(a,v)
                regs=list(range(16));regs[2:5]=[0x027ef000,0x02210000,0x021b2000]
                regs[13:16]=[self.stack,0x03000000,self.at+4]
                out,flags,pc=p.run(regs,0xa000001f,{0x021b0100},{})
                self.assertEqual((out[4]!=0x021b2000),expected)
                self.assertEqual(out[:4],regs[:4]);self.assertEqual(flags,0xa000001f)
                self.assertEqual(pc,0x021b0100)

    def test_heavy_route_requires_paired_accepted_conductor_hp_loss_and_close_side(self):
        for result,after,config,stale,far in ((4,900,0x0215a52c,False,False),
                (1,900,0x0215a52c,False,False),(4,1000,0x0215a52c,False,False),
                (4,900,0x02137840,False,False),(4,900,0x0215a52c,True,False),
                (4,900,0x0215a52c,False,True)):
            with self.subTest(result=result,after=after,config=config,stale=stale,far=far):
                p=self.fixture(node=7,action=64);p.put(self.motion+0x254,64)
                info,cell,victim,vmotion=0x02210000,0x02211000,0x02220000,0x02221000
                for at,v in ((info,2),(cell,self.hero),(victim,0x021301d0),
                    (victim+0x40,config),(victim+0x30,vmotion),(victim+0x44,1000),
                    (vmotion,victim),(vmotion+0x7c,0x20000 if far else 0x8000),
                    (vmotion+0x160,0),(vmotion+0x80,0),(vmotion+0x164,0),
                    (self.motion+0x7c,0),(self.motion+0x160,0),(self.motion+0x80,0),
                    (self.motion+0x164,0),(self.motion+0x180,1)):
                    p.put(at,v)
                def fresh(q,r,c):r[0]=int(not stale and r[0]==victim);return c
                regs=list(range(16));regs[1:5]=[victim+8,cell,info,0x021b2000]
                regs[13:16]=[self.stack,0x03000000,self.at+4]
                p.run(regs,0x1f,{0x021b0100},{0x02152c68:fresh})
                p.put(victim+0x44,after);p.put(self.stack+84,result);p.put(self.stack+8,self.hero)
                regs=list(range(16));regs[13:16]=[self.stack,0x03000000,self.at+28]
                out,flags,pc=p.run(regs,0xa000001f,{0x021b0400},{0x02152c68:fresh})
                self.assertEqual(out[:15],regs[:15]);self.assertEqual(flags,0xa000001f)
                self.assertEqual(pc,0x021b0400)
                p.put(self.ctl+0x80,9);p.put(self.motion+0x258,66)
                for off in (0x2c,0x38,0x3c):p.put(self.stack+off,12)
                regs=list(range(16));regs[0],regs[4]=1,self.motion
                regs[13:16]=[self.stack,0x03000000,self.at]
                p.run(regs,0x1f,{self.old},{0x02152c68:fresh})
                actual=[p.get(self.stack+off) for off in (0x2c,0x38,0x3c)]
                expected=[6009,6010,6011] if result==4 and after<1000 and config==0x0215a52c and not stale and not far else [6000,6001,6002]
                self.assertEqual(actual,expected)

    def test_heavy_end_preserves_queued_y_for_fresh_native_string(self):
        p=self.fixture();p.put(0x021a0080+68,self.ctl);p.put(0x021a0080+96,2)
        regs=list(range(16));regs[5],regs[8]=1,self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+12]
        out,flags,pc=p.run(regs,0xa000001f,{0x020b572c,0x020b54cc},{})
        self.assertEqual(pc,0x020b572c);self.assertEqual(flags,0xa000001f)
        self.assertEqual(out[:15],regs[:15]);self.assertEqual(p.get(self.ctl+0x80),0)
        self.assertEqual(p.get(0x021a0080+96),0)

    def test_no_automatic_advance_only_owned_node9(self):
        for kw,stop in (({},0x020b572c),({'owned':False},0x020b5698),
                        ({'form':0},0x020b5698),({'node':7,'action':64},0x020b5698)):
            p=self.fixture(**kw);p.put(self.motion+0x254,kw.get('action',66));p.put(self.ctl+0x90,0x0300000a)
            regs=list(range(16));regs[8]=self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+24]
            out,flags,pc=p.run(regs,0xa000001f,{0x020b572c,0x020b5698},{})
            self.assertEqual(pc,stop);self.assertEqual(flags,0xa000001f)
            self.assertEqual(out[1:15],regs[1:15])
            self.assertEqual(out[0],regs[0] if stop==0x020b572c else 3)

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

    def test_dtcm_attacker_cell_installs_hook_and_preserves_abi(self):
        for cell in (0x027e0000,0x027ef000,0x027ffffc):
            with self.subTest(cell=cell):
                p=self.fixture(node=10,action=67);p.put(self.motion+0x254,67)
                p.put(0x02210000,0x1c);p.put(cell,self.hero)
                regs=list(range(16));regs[2:5]=[cell,0x02210000,0x021b2000]
                regs[13:16]=[self.stack,0x03000000,self.at+4]
                out,flags,pc=p.run(regs,0xa000001f,{0x021b0100},{})
                self.assertEqual(out[:4],regs[:4]);self.assertNotEqual(out[4],0x021b2000)
                self.assertEqual((flags,pc),(0xa000001f,0x021b0100))

    def test_repeat_retains_only_existing_plain_y(self):
        record,payload=0x02210000,0x02211000
        for command,direction,expected in ((1,8,3),(1,4,1),(3,8,1)):
            p=self.fixture();p.put(self.motion+0x254,66);p.put(self.motion+0x178,7)
            p.put(self.ctl+0x2c,1);p.put(record,command);p.put(record+4,1)
            p.put(record+8,payload);p.put(payload+4,direction)
            p.put(0x02145a48,0);p.put(0x02145a4a,0);p.put(0x02145a4e,0x800)
            def iterator(q,r,c):q.put(r[0]+16,record);return c
            regs=list(range(16));regs[0]=self.ctl;regs[13:16]=[self.stack,0x03000000,self.at+8]
            p.run(regs,0x1f,{0x021b0200},{0x020d02d8:iterator})
            self.assertEqual(p.get(record+4),expected)

    def test_drag_lease_stops_after_crossing_or_interruption(self):
        for x,state,live,expected,victim_tick,enemy_state in ((0,46,True,0xffffc000,False,49),
                (-0x3000,46,True,0,False,49), (-0x3000,46,True,0,True,49),
                (-0x3000,46,True,0,True,48), (0,63,True,0,False,49),
                (0,46,False,0xffffc000,False,49)):
            with self.subTest(x=x,state=state,live=live):
                p=self.fixture(node=10,action=67,state=state)
                p.put(self.motion+0x254,67);p.put(self.motion+0x7c,0);p.put(self.motion+0x160,0)
                enemy, em, ec = 0x02220000,0x02221000,0x02222000
                for at,value in ((enemy,0x021301d0),(enemy+0x40,0x02137840),
                    (enemy+0x30,em),(enemy+0x44,100),(enemy+0x18,0xffffc000),
                    (em,enemy),(em+0x1f8,ec),(em+0x7c,x & 0xffffffff),
                    (em+0x160,0),(ec+0x44,enemy),(ec+0x14,enemy_state),
                    (0x021a0080+16,enemy),(0x021a0080+20,em),
                    (0x021a0080+24,0xffffc000),(0x021a0080+28,65),
                    (0x021a0080+32,self.hero),(0x021a0080+36,0)):
                    p.put(at,value)
                def fresh(q,r,c):r[0]=int(live and r[0]==enemy);return c
                regs=list(range(16));regs[4]=enemy if victim_tick else self.hero
                regs[13:16]=[self.stack,0x03000000,self.at+16]
                out,flags,pc=p.run(regs,0xa000001f,{0x021b0300},{0x02152c68:fresh})
                self.assertEqual(out[:15],regs[:15]);self.assertEqual(flags,0xa000001f)
                self.assertEqual(pc,0x021b0300);self.assertEqual(p.get(enemy+0x18),expected)

    def test_drag_lease_survives_native_hurtfall_before_stop(self):
        p=self.fixture(node=10,action=67);enemy,motion,ctl=0x02220000,0x02221000,0x02222000
        for at,value in ((enemy,0x021301d0),(enemy+0x40,0x02137840),(enemy+0x44,100),
            (enemy+0x30,motion),(enemy+0x18,0xffffc000),(motion,enemy),(motion+0x1f8,ctl),
            (motion+0x7c,0x4000),(motion+0x160,0),(ctl+0x44,enemy),
            (self.motion+0x254,67),(self.motion+0x7c,0),(self.motion+0x160,0),
            (0x021a0080+16,enemy),(0x021a0080+20,motion),(0x021a0080+24,0xffffc000),
            (0x021a0080+28,65),(0x021a0080+32,self.hero),(0x021a0080+36,0)):
            p.put(at,value)
        def fresh(q,r,c):r[0]=int(r[0]==enemy);return c
        for enemy_state,x,expected in ((45,0x4000,enemy),(48,0x1000,enemy),(49,-0x3000,0)):
            p.put(ctl+0x14,enemy_state);p.put(motion+0x7c,x & 0xffffffff)
            regs=list(range(16));regs[4]=enemy;regs[13:16]=[self.stack,0x03000000,self.at+16]
            p.run(regs,0x1f,{0x021b0300},{0x02152c68:fresh})
            self.assertEqual(p.get(0x021a0080+16),expected)
        self.assertEqual(p.get(enemy+0x18),0)

    def test_lease_stop_preserves_opposite_velocity(self):
        p=self.fixture(node=10,action=67);enemy,motion,ctl=0x02220000,0x02221000,0x02222000
        for at,value in ((enemy,0x021301d0),(enemy+0x40,0x02137840),(enemy+0x44,100),
            (enemy+0x30,motion),(enemy+0x18,0x1000),(motion,enemy),(motion+0x1f8,ctl),
            (ctl+0x44,enemy),(ctl+0x14,49),(self.motion+0x254,67),
            (0x021a0080+16,enemy),(0x021a0080+20,motion),(0x021a0080+24,0xffffc000),
            (0x021a0080+28,65),(0x021a0080+32,self.hero),(0x021a0080+36,31)):
            p.put(at,value)
        def fresh(q,r,c):r[0]=int(r[0]==enemy);return c
        regs=list(range(16));regs[4]=self.hero;regs[13:16]=[self.stack,0x03000000,self.at+16]
        p.run(regs,0x1f,{0x021b0300},{0x02152c68:fresh})
        self.assertEqual(p.get(enemy+0x18),0x1000)
        self.assertEqual(p.get(0x021a0080+16),0)

    def test_line_advance_uses_small_native_velocity_only_in_scoped_windows(self):
        for clock,face,form,owned,state,start,expected in ((1,1,1,True,46,0,0x800),
                (6,0,1,True,46,0,0xfffff800),(11,1,1,True,46,0,0x800),
                (4,1,1,True,46,0x800,0),(1,1,0,True,46,0,0),
                (1,1,1,False,46,0,0),(1,1,1,True,53,0,0),
                (1,1,1,True,46,0x4000,0x4000)):
            with self.subTest(clock=clock,face=face,form=form,owned=owned,state=state,start=start):
                p=self.fixture(state=state,form=form,owned=owned)
                for a,v in ((self.motion+0x254,66),(self.motion+0x178,clock),
                            (self.motion+0x180,face),(self.hero+0x18,start)):p.put(a,v)
                regs=list(range(16));regs[4]=self.hero;regs[13:16]=[self.stack,0x03000000,self.at+16]
                out,flags,pc=p.run(regs,0xa000001f,{0x021b0300},{})
                self.assertEqual(p.get(self.hero+0x18),expected)
                self.assertEqual(out[:15],regs[:15]);self.assertEqual(flags,0xa000001f)
                self.assertEqual(pc,0x021b0300)

    def test_other_victim_does_not_steal_drag_lease(self):
        p=self.fixture(node=10,action=67);p.put(self.motion+0x254,67)
        info,nested,cell=0x02210000,0x02211000,0x02212000
        victim,vtable,result,receive=0x02220000,0x02222000,0x02223000,0x021b1000
        for a,v in ((info,0x1c),(info+16,nested),(nested+20,0x1c),(cell,self.hero),
                (victim+8,vtable),(vtable+0x40,receive),(0x021a0080+16,0x02230000)):
            p.put(a,v)
        regs=list(range(16));regs[2:5]=[cell,info,0x021b2000]
        regs[13:16]=[self.stack,0x03000000,self.at+4]
        out,_,_=p.run(regs,0x1f,{0x021b0100},{})
        p.put(self.stack,0x1000);seen=[]
        def native(q,r,c):seen.append((q.get(r[3]),q.get(r[13])));return c
        regs=list(range(100,116));regs[:4]=[result,victim+8,cell,info]
        regs[13:]=[self.stack,0x03000000,out[4]]
        p.run(regs,0x1f,{0x03000000},{receive:native})
        self.assertEqual(seen,[(0x1c,0x1000)])
        self.assertEqual(p.get(0x021a0080+16),0x02230000)

    def test_foreign_character_update_does_not_clear_drag(self):
        p=self.fixture();p.put(0x021a0080+16,0x02220000)
        foreign=0x02230000;p.put(foreign,0x021301d0);p.put(foreign+0x30,0)
        p.put(0x021a0080+32,self.hero)
        regs=list(range(16));regs[4]=foreign
        regs[13:16]=[self.stack,0x03000000,self.at+16]
        out,flags,pc=p.run(regs,0xa000001f,{0x021b0300},{})
        self.assertEqual(p.get(0x021a0080+16),0x02220000)
        self.assertEqual(out[:15],regs[:15]);self.assertEqual(flags,0xa000001f)
        self.assertEqual(pc,0x021b0300)
        p.put(foreign,0x0212e3f0)
        p.run(regs,0x1f,{0x021b0300},{})
        self.assertEqual(p.get(0x021a0080+16),0)

    def test_receiver_drag_requires_live_grounded_known_light_and_isolated_info(self):
        # Native dispatcher hook receives a stack/main-RAM actor cell and info.
        for live, config, floor, expected, accepted, x in ((True,0x02137840,4096,0x26,True,0x10000),
                (True,0x02137840,4096,0x26,True,-0x10000),
                (True,0x02137840,4096,0x26,False,0x10000),
                (True,0x0215a430,4096,0x26,True,0x10000), (False,0x02137840,4096,0x1c,True,0x10000),
                (True,0x0215a52c,4096,0x1c,True,0x10000), (True,0x02137840,0,0x1c,True,0x10000)):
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
                    (vmotion,victim),(vmotion+0x2ac,floor),(result,0),
                    (vmotion+0x7c,x & 0xffffffff),(vmotion+0x160,0),
                    (self.motion+0x7c,0),(self.motion+0x160,0),(victim+0x18,0)):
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
                    q.put(r[0],4 if accepted else 1)
                    return c
                regs=list(range(100,116)); regs[:4]=[result,victim+8,cell,info]
                regs[13:]=[self.stack,0x03000000,wrapper]
                out,_,_=p.run(regs,0x1f,{0x03000000},{0x02152c68:fresh,receiver:native})
                self.assertEqual(seen,[(expected,expected,0x1000)])
                self.assertEqual((p.get(info),p.get(info+16),p.get(nested+20)),(0x1c,nested,0x1c))
                self.assertEqual(out[4:12],regs[4:12])
                self.assertEqual(out[13],self.stack)
                self.assertEqual(p.get(victim+0x18), (0xffffc000 if x>0 else 0x4000) if expected==0x26 and accepted else 0)


if __name__ == '__main__':
    unittest.main()
