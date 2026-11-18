"""Copied-current-battery native input probes for a Pursuit candidate."""
import argparse
import ctypes as ct
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import talon_pounce_lab as p, wos_tool as w

CASES = ('early', 'normal', 'late', 'down', 'second', 'none', 'held', 'unowned', 'preheld', 'side', 'whiff', 'protected', 'expiry', 'switch', 'jump', 'second_target', 'terminal', 'branch', 'hurt_fixture', 'death_fixture', 'room_return', 'shared_off')


def run(rom, out, case, tag, capture=False):
    meta = json.loads(rom.with_suffix('.build.json').read_text(encoding='utf-8'))
    state = meta['relentless_pursuit']['runtime']['state']
    observations = []
    target = []
    diagnostic_hits = []
    original = p.k._run
    delays = {'early': 108, 'normal': 112, 'late': 130, 'down': 112,
              'second': 150, 'none': 112, 'held': 112, 'unowned': 135,
              'preheld': 112, 'side': 112, 'whiff': 135, 'protected': 135,
              'expiry': 160, 'switch': 135, 'jump': 135, 'second_target': 112,
              'terminal': 238, 'branch': 202, 'hurt_fixture': 112, 'death_fixture': 112, 'shared_off': 112}
    delay = delays[case]

    def execute(candidate, run_tag, inputs, **kw):
        inputs[:] = [p.press(33, 37, 'Right'), p.press(40, 43, 'Y'),
                     p.press(79, 150 if case == 'preheld' else 82, 'Y'),
                     p.press(100, 111, *(['Down', 'R'] if case == 'down' else ['Right', 'R'] if case in ('side', 'second_target') else ['R']))]
        if case not in ('none', 'preheld'):
            inputs.append(p.press(delay, 150 if case == 'held' else delay+3, 'Y'))
        if case in ('terminal', 'branch'):
            fourth = 160 if case == 'terminal' else 172
            inputs[:] = [p.press(33, 37, 'Right'), p.press(40, 43, 'Y'),
                         p.press(79, 82, 'Y'), p.press(120, 123, 'Y'),
                         p.press(fourth, fourth+3, 'Y'), p.press(delay-12, delay-9, 'R'),
                         p.press(delay, delay+3, 'Y')]
            kw['frames'] = 310
            if case == 'branch':
                kw['bits'] |= 1 << 23
        if case == 'second':
            inputs.append(p.press(124, 128, 'R'))
        if case == 'switch':
            inputs.append(p.press(115, 120, 'L'))
        if case == 'jump':
            inputs.append(p.press(115, 120, 'B'))
        if capture:
            kw['caps'] = range(36, min(kw['frames'], 166))
        kw['bits'] |= 0x280
        if case == 'shared_off':
            kw['bits'] &= ~0x280
            kw['clear'] |= 0x280
        if case == 'unowned':
            kw['bits'] &= ~p.POUNCE
            kw['clear'] |= p.POUNCE
        prior = kw['extra_hook']

        def observe(frame, lib):
            teleport = p.k.teleport
            if case in ('whiff', 'second_target') and frame == 40:
                def move_far(ptr, ram, motion, x, y):
                    if case == 'whiff' and 90*p.UNIT < x < 120*p.UNIT:
                        x += 37*p.UNIT
                    elif case == 'second_target' and x == 18*p.UNIT:
                        x = 110*p.UNIT
                    return teleport(ptr, ram, motion, x, y)
                p.k.teleport = move_far
            try:
                prior(frame, lib)
            finally:
                p.k.teleport = teleport
            if frame >= 0:
                ptr, ram = p.k.ram_of(lib)
                if case in ('terminal', 'branch') and frame == 40:
                    actor = p.k.enemies(ram)[1]['actor']
                    ct.memmove(ptr+actor-p.BASE+0x44, struct.pack('<I', 0x20000), 4)
                if case in ('hurt_fixture', 'death_fixture') and frame == 115:
                    player = p.k.p.sample(ram)
                    ctl = ptr + player['controller']['address'] - p.BASE
                    value = 63 if case == 'hurt_fixture' else 80
                    ct.memmove(ctl+0x14, struct.pack('<I', value), 4)
                    ct.memmove(ctl+4, b'\1', 1)
                    if case == 'death_fixture':
                        stats = w.u32(ram, p.k.STATS_POINTER-p.BASE)-p.BASE
                        ct.memmove(ptr+stats+0x84, bytes(4), 4)
                if case == 'protected' and frame == 40:
                    target.append(p.k.enemies(ram)[1]['controller'])
                if case == 'second_target' and frame == 40:
                    target.append(p.k.enemies(ram)[0]['actor'])
                if case == 'second_target' and target:
                    e = next((e for e in p.k.enemies(ram) if e['actor'] == target[0]), None)
                    if e:
                        observations.append(('target', frame, e['hp'], e['state'], e['position']))
                if case == 'protected' and target and 41 <= frame <= 102:
                    ctl = ptr + target[0] - p.BASE
                    ct.memmove(ctl+0x14, struct.pack('<I', 51), 4)
                    ct.memmove(ctl+8, bytes(4), 4)
                    ct.memmove(ctl+4, b'\1', 1)
                observations.append((frame, struct.unpack_from('<9I', ram, state-p.BASE)))
                if 'pursuit_probe_state' in meta:
                    base = meta['pursuit_probe_state'] - p.BASE
                    count = min(struct.unpack_from('<I', ram, base)[0], 32)
                    diagnostic_hits[:] = [struct.unpack_from('<6I', ram, base+4+i*24) for i in range(count)]
        kw['extra_hook'] = observe
        return original(candidate, run_tag, inputs, **kw)

    p.k._run = execute
    try:
        args = argparse.Namespace(out=out, case='taps', rom=rom, tag=tag, capture=capture)
        report = p.training(args, meta, w.sha256(rom.read_bytes()))
    finally:
        p.k._run = original
    target_rows = [v for v in observations if v[0] == 'target']
    observations = [v for v in observations if v[0] != 'target']
    rows = report['rows']
    after = [r for r in rows if r['f'] >= delay and r['st'] == 46]
    node = after[0]['node'] if after else None
    hits = [f for f in report['contacts'] if f >= delay]
    checks = dict(battery_unchanged=report['checks']['battery_unchanged'],
                  black_form=report['checks']['trained_in_requested_form'],
                  first_two_hp_hits=any(40 <= f < 79 for f in report['contacts']) and
                                    any(79 <= f < 100 for f in report['contacts']))
    if case in ('whiff', 'protected'):
        checks.pop('first_two_hp_hits')
        checks['no_initial_damage'] = not [f for f in report['contacts'] if f < delay]
        checks['no_armed_token'] = not any(v[1][5] for v in observations[:delay])
        checks['fresh_native_string'] = node == 5
    elif case in ('early', 'normal', 'late', 'held', 'side', 'shared_off'):
        checks.update(next_native_node=node == 7, followup_hp_hit=bool(hits))
    elif case == 'down':
        checks['native_drill_kick'] = any(r['st'] == 49 for r in rows[delay:delay+15])
    elif case in ('none', 'preheld'):
        checks['no_automatic_followup'] = not hits
    elif case in ('terminal', 'branch'):
        expected = 8 if case == 'terminal' else 9
        checks['target_node_was_reached'] = any(r['node'] == expected for r in rows[:delay])
        checks['expected_followup'] = node == (5 if case == 'terminal' else 10)
    elif case == 'second_target':
        checks['second_target_hp_hit'] = bool(target_rows) and any(r[2] < next(v[2] for v in reversed(target_rows) if v[1] < delay) for r in target_rows if r[1] >= delay)
        checks['next_native_node'] = node == 7
    elif case in ('hurt_fixture', 'death_fixture'):
        wanted = 63 if case == 'hurt_fixture' else 80
        checks['native_interruption_entered'] = any(r['st'] in ((63, 64, 65, 66, 67, 68) if wanted == 63 else (80, 81)) for r in rows if 116 <= r['f'] <= 125)
        checks['cleared_after_interruption'] = all(v[1][5] == 0 for v in observations if 120 <= v[0] <= 130)
        checks['no_buffered_followup'] = not any(r['st'] == 46 for r in rows if 120 <= r['f'] <= 140)
    elif case in ('switch', 'jump'):
        wanted = (lambda r: r['form'] == 0) if case == 'switch' else (lambda r: r['st'] in (15, 19))
        changed = [r['f'] for r in rows if r['f'] >= 115 and wanted(r)]
        checks['native_transition'] = bool(changed)
        checks['cleared_after_transition'] = bool(changed) and all(v[1][5] == 0 for v in observations if v[0] >= changed[0]+2)
    elif case in ('second', 'unowned', 'expiry'):
        checks['fresh_native_string'] = node == 5
    report.update(disposable_interrupt_fixture=(case if case in ('hurt_fixture', 'death_fixture') else None), case=case, checks=checks, passed=all(checks.values()),
                  continuation_node=node, continuation_hp_contacts=hits,
                  pursuit_states=observations, second_target=target_rows, diagnostic_hits=diagnostic_hits,
                  limits=report['limits'] + ' These isolated cases do not establish feel, '
                         'ignored-hit filtering, lifecycle cleanup or real counterplay.')
    if case in ('terminal', 'branch'):
        report['limits'] += ' Target HP was raised to 0x20000 in disposable RAM at setup.'
    elif case == 'protected':
        report['limits'] += ' Target state51/clock0 was repeatedly staged in disposable RAM during the initial strikes.'
    elif case == 'whiff':
        report['limits'] += ' The target was initially placed out of range and could move afterward.'
    elif case == 'second_target':
        report['limits'] += ' The second target was positioned at setup and ran its native AI afterward.'
    w.write_json(out / 'result.json', report)
    print(json.dumps(dict(case=case, passed=report['passed'], checks=checks,
                          node=node, hits=hits, evidence=str(out/'result.json'))))
    return 0 if report['passed'] else 1


def room_return(rom, out, tag):
    """Native pause-menu return after a buffered Y; copied save and staged actors."""
    from tools import vortex_forge_lab as v
    actual, before, copied = v.copy_current(out)
    meta = json.loads(rom.with_suffix('.build.json').read_text(encoding='utf-8'))
    state = meta['relentless_pursuit']['runtime']['state']-p.BASE
    observed, buttons = [], set()
    inputs = [p.press(33, 37, 'Right'), p.press(40, 43, 'Y'), p.press(79, 82, 'Y'),
              p.press(100, 103, 'R'), p.press(112, 115, 'Y'), p.press(116, 122, 'Start'),
              p.press(176, 182, 'Down'), p.press(216, 222, 'Down'), p.press(256, 262, 'Down'),
              p.press(296, 302, 'A'), p.press(346, 352, 'A')]
    native_rows = p.k.rows_from
    p.k.rows_from = lambda path: v.current_prefix(path) if str(path).endswith('oscorp-owned.json') else native_rows(path)
    def observe(frame, lib):
        ptr, ram = p.k.ram_of(lib)
        if -10 <= frame < 50:
            for e in p.k.enemies(ram):
                if e['state'] in (0, 1, 2, 15):
                    ctl = ptr+e['controller']-p.BASE
                    ct.memmove(ctl+0x14, bytes(4), 4)
                    ct.memmove(ctl+4, b'\1', 1)
        if frame < 0:
            return
        buttons.clear()
        try:
            player = p.k.p.sample(ram)
            actor = player['actor_address']-p.BASE
            form = w.u32(ram, actor+0x34)
            if 4 <= frame < 10 and form != 1 and player['controller']['state_id_candidate'] != 59:
                buttons.add('L')
            if frame == 40:
                enemies = p.k.enemies(ram)
                x, y = player['position_q12_candidate']
                for i, enemy in enumerate(enemies):
                    motion = w.u32(ram, enemy['actor']-p.BASE+0x30)-p.BASE
                    p.k.teleport(ptr, ram, motion, x+5*p.UNIT if i == 1 else (18+12*i)*p.UNIT, y+p.UNIT)
            actor_address = player['actor_address']
            player_state = player['controller']['state_id_candidate']
        except (ValueError, TypeError, KeyError):
            actor_address = player_state = None
        stats = w.u32(ram, p.k.STATS_POINTER-p.BASE)-p.BASE
        room = w.u32(ram, stats) if 0 <= stats < len(ram)-0x98 else None
        words = struct.unpack_from('<9I', ram, state)
        observed.append(dict(frame=frame, room=room, actor=actor_address, player_state=player_state, phase=words[5], fresh=words[7]))
    try:
        route, _ = p.k._run(rom, tag, inputs, frames=500, bits=p.POUNCE|0x280,
                            clear=p.QUICK, sparring=True, start_x=100*p.UNIT,
                            save=copied, caps=(180, 300, 390, 480), extra_hook=observe,
                            core_options=p.OPTIONS, live_buttons=buttons)
    finally:
        p.k.rows_from = native_rows
    initial = next((r['room'] for r in observed if r['frame'] == 112), None)
    armed = any(r['phase'] == 3 and r['fresh'] for r in observed if 112 <= r['frame'] <= 116)
    initial_actor = next((r['actor'] for r in observed if r['frame'] == 112), None)
    arrived = [r for r in observed if r['frame'] > 300 and r['room'] is not None and r['room'] != initial and r['actor'] and r['actor'] != initial_actor]
    cleared = [r for r in observed if arrived and r['frame'] >= arrived[0]['frame'] and r['phase'] == 0]
    checks = dict(buffer_armed_before_return=armed, native_room_changed=bool(arrived),
                  cleared_on_new_actor_updates=bool(cleared) and cleared[0]['frame']-arrived[0]['frame'] <= 12 and all(r['phase'] == 0 for r in observed if r['frame'] >= cleared[0]['frame']),
                  no_attack_before_clear=bool(cleared) and not any(r['player_state'] == 46 for r in observed if arrived[0]['frame'] <= r['frame'] <= cleared[0]['frame']),
                  actual_and_copy_unchanged=actual.read_bytes() == before == copied.read_bytes())
    report = dict(case='room_return', passed=all(checks.values()), checks=checks, rows=observed,
                  initial_room=initial, initial_actor=initial_actor, arrival=arrived[0] if arrived else None, cleared=cleared[0] if cleared else None, inputs=inputs,
                  rom_sha256=w.sha256(rom.read_bytes()), battery_sha256=w.sha256(before), route=str(route),
                  limits='Latest actual DSV copied. Player/enemies staged and enemy setup held only before frame50; native pause-menu Return performs the room load. Training recovery/healing remains enabled.')
    w.write_json(out/'result.json', report)
    print(json.dumps(dict(passed=report['passed'], checks=checks, initial_room=initial,
                          arrival=report['arrival'], evidence=str(out/'result.json'))))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--case', choices=CASES, required=True)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--capture', action='store_true')
    args = parser.parse_args()
    sys.exit(room_return(args.rom, args.out, args.tag) if args.case == 'room_return' else
             run(args.rom, args.out, args.case, args.tag, args.capture))
