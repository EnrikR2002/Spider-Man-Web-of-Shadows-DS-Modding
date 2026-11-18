"""Private exact-v0.42.0 post-pass for the Relentless Pursuit trial."""
import argparse
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import midnight_voltage, release_info, spider2099, tasm_kit as kit, wos_tool as w
from tools.crane_arm import assembled
from tools.crane_row import target
from tools.qol_suits_menu import StringSlots

VERSION = '0.43.0'
DATE = '2026-11-17'
PARENT = release_info.PROFILE_INFO['tasm-v0.42.0']
PARENT_PATH = ROOT / 'build/version-0.42.0-final/Versioned.nds'
# Current head words are from engine_map.py hooks and disassembly of v0.42.0.
HOOKS = ((0x020c3374, 0xea02d5b2), (0x020b4888, 0xea03106e),
         (0x0207862c, 0xea03bc84), (0x020b5c58, 0xea0273f2),
         (0x020b57a0, 0xea027532), (0x020b69b8, 0xea027aa0),
         (0x020c3120, 0xe7900201), (0x020c31bc, 0xe7900201))
# Restoring the predecessor removes every Pounce-specific private route.
RESTORE = ((0x02070484, 0xea042170, 0xea041d69),
           (0x02073b60, 0xea0413ba, 0xea040050),
           (0x02078628, 0xea040109, 0xea03fd03))
# Observed predecessor of the v0.42 think hook.
OLD_THINK_WORD = 0xea030c6c
TEXT = {50: f'TASM v{VERSION}\nPress a button to start', 74: f'Options v{VERSION}',
        219: 'Relentless Pursuit', 220: 'Relentless Pursuit',
        221: 'After a claw hit, evade with \ue604.\nTap \ue601 to continue your combo.',
        224: 'Requires Relentless Pursuit.'}


def verify_arm_scope(old, new, data):
    """Refuse any existing-ARM edit outside hooks and the allocator contract."""
    old_end, new_end = len(old)-36, len(new)-36
    growth = new_end-old_end
    if growth <= 0 or growth % 0x1000:
        raise ValueError('Unexpected Pursuit autoload allocation size')
    allowed = set()
    for site, _ in HOOKS:
        allowed.update(range(site-kit.BASE, site-kit.BASE+4))
    for site, _, _ in RESTORE:
        allowed.update(range(site-kit.BASE, site-kit.BASE+4))
    allowed.update(range(kit.TABLE_POINTERS, kit.TABLE_POINTERS+8))
    allowed.update(range(kit.ARENA_LOWER, kit.ARENA_LOWER+4))
    if any(old[i] != new[i] and i not in allowed for i in range(old_end)):
        raise ValueError('Unexpected existing ARM9 byte changed')
    if old[old_end:old_end+24] != new[new_end:new_end+24]:
        raise ValueError('Autoload trailer changed')
    old_table = struct.unpack_from('<3I', old, old_end+24)
    new_table = struct.unpack_from('<3I', new, new_end+24)
    if new_table != (old_table[0], old_table[1]+growth, old_table[2]):
        raise ValueError('Unexpected autoload table relocation')
    data = bytes(data)
    if len(data) > growth or new[old_end:new_end] != data + bytes(growth-len(data)):
        raise ValueError('Unexpected Pursuit code block or allocation padding')
    return dict(existing_hook_words=len(HOOKS)+len(RESTORE),
                allocator_offsets=[kit.TABLE_POINTERS, kit.ARENA_LOWER],
                allocation_bytes=growth, previous_autoload_trailer_unchanged=True)


def apply_rom(rom):
    if w.sha256(rom) != PARENT['rom_sha256']:
        raise ValueError('Relentless Pursuit requires exact v0.42.0')
    header = w.parse_header(rom)
    arm = rom[header['arm9_offset']:header['arm9_offset'] + header['arm9_size']]
    if w.sha256(arm) != PARENT['arm9_sha256']:
        raise ValueError('Unexpected v0.42.0 ARM9')
    names, blobs = spider2099.resources(rom)
    before = tuple(blobs)
    import mod
    _, clean, manifest = mod.load_clean()
    for name in ('American.strings', 'English.strings'):
        index = names.index(name)
        entry = next(e for e in manifest['entries'] if e['name'] == name)
        slots = StringSlots(clean[entry['offset']:entry['offset'] + entry['size']])
        raw = slots.grown(blobs[index], TEXT)
        blobs[index] = raw + bytes((len(before[index]) - len(raw)) % 4)
    changed = [name for name, old, new in zip(names, before, blobs) if old != new]
    if set(changed) != {'American.strings', 'English.strings'}:
        raise ValueError('Unexpected Pursuit resource scope')
    rt = midnight_voltage.Runtime.__new__(midnight_voltage.Runtime)
    rt.rom, rt.header, rt.arm, rt.new = rom, header, arm, bytearray(arm)
    rt.end, rt.data = len(arm) - 36, bytearray()
    rt.start = kit.TARGET + rt.end - kit.SOURCE
    state = rt.alloc(bytes(36))
    start = rt.alloc()
    source = Path(__file__).with_suffix('.s').read_text(encoding='utf-8')
    source = source.replace('STATE', f'0x{state:08x}').replace(
        'OLD_THINK', f'0x{target(0x020b4888, OLD_THINK_WORD):08x}')
    rt.data.extend(assembled(source, start))
    for i, (site, expected) in enumerate(HOOKS):
        if w.u32(arm, site-kit.BASE) != expected:
            raise ValueError(f'Unexpected hook at {site:#x}')
        rt.hook(site, start + 4*i)
    for site, expected, predecessor in RESTORE:
        if w.u32(arm, site-kit.BASE) != expected:
            raise ValueError(f'Unexpected Pounce hook at {site:#x}')
        struct.pack_into('<I', rt.new, site-kit.BASE, predecessor)
    result = rt.finish()
    result = w.rebuild_rom(result, {'Glob.bin': w.pack_glob(names, blobs)})
    checked = w.validate_rom(result, target=True)
    h = checked['header']
    out_arm = result[h['arm9_offset']:h['arm9_offset']+h['arm9_size']]
    scope = verify_arm_scope(arm, out_arm, rt.data)
    report = dict(version=VERSION, parent_sha256=PARENT['rom_sha256'],
                  rom_sha256=w.sha256(result), arm9_sha256=w.sha256(out_arm),
                  modified_resources=changed, arm9_scope=scope, runtime=dict(state=state, entry=start,
                  bytes=len(rt.data)-36, hooks=[dict(site=s, old=e) for s,e in HOOKS]),
                  ownership=dict(event=334, bit=25, price=225))
    pin = release_info.PROFILE_INFO.get('tasm-v'+VERSION, {})
    for key in ('rom_sha256', 'arm9_sha256'):
        if pin.get(key) and pin[key] != report[key]:
            raise ValueError('Pursuit differs from immutable release pin')
    return result, report


def generate(output):
    if not output.resolve().is_relative_to((ROOT / 'build').resolve()):
        raise ValueError('Candidates belong in build/')
    result, report = apply_rom(PARENT_PATH.read_bytes())
    path = output / 'Versioned.nds'
    validation = w.validate_rom(result, target=True)
    glob = next(e for e in validation['nitrofs'] if e['name'] == 'Glob.bin')
    meta = json.loads(PARENT_PATH.with_suffix('.build.json').read_text(encoding='utf-8'))
    meta.update(relentless_pursuit=report, release_version=VERSION, release_date=DATE,
                output=str(path.resolve()), output_rom_sha256=report['rom_sha256'],
                output_glob_sha256=w.sha256(result[glob['start']:glob['end']]),
                rom_size=len(result), used_rom_size=validation['header']['used_rom_size'],
                nitrofs=validation['nitrofs'], header_crc16=validation['header']['header_crc16'])
    w.atomic_write(path, result, sources=(PARENT_PATH,))
    w.write_json(path.with_suffix('.build.json'), meta)
    recipe = json.loads((ROOT / 'reference/gameplay_profile.json').read_text(encoding='utf-8'))
    recipe.update(profile='tasm-v'+VERSION, release_version=VERSION)
    w.write_json(output / 'gameplay_profile.json', recipe)
    w.write_json(output / 'changes.json', report)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    print(generate(parser.parse_args().out))
