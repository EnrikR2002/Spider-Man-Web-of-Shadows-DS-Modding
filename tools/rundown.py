"""Private exact-v0.43.0 post-pass for the Rundown trial."""
import argparse
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import midnight_voltage, oscorp_resources, release_info, rundown_art as art, spider2099, tasm_kit as kit, wos_tool as w
from tools.animation_rig import AnimationRig
from tools.crane_arm import assembled
from tools.crane_row import target
from tools.qol_suits_menu import StringSlots, decode_grown

VERSION = '0.44.0'
DATE = '2026-11-18'
PARENT = release_info.PROFILE_INFO['tasm-v0.43.0']
PARENT_PATH = ROOT / 'build/version-0.43.0-final/Versioned.nds'
# Current words and chain destinations: engine_map hooks, published v0.43.0.
HOOKS = ((0x020b4da0, 0xea02eb9e, False),
         (0x0207862c, 0xea040506, False),
         (0x020b4888, 0xea03146e, False),
         (0x02073b60, 0xea040050, False),
         (0x02078628, 0xea03fd03, False),
         (0x02070484, 0xea041d69, False))
STATE_BYTES = 64
TEXT = {50: f'TASM v{VERSION}\nPress a button to start', 74: f'Options v{VERSION}',
        204: 'Rundown', 205: 'Rundown',
        206: 'After a ground dash hit, tap \ue602 again.\nChain up to two follow-up dashes.\nResistant foes: shoulder check.'}
PARENT_TEXT = {50: 'TASM v0.43.0\nPress a button to start', 74: 'Options v0.43.0',
               204: "Hunter's Return", 205: "Hunter's Return",
               206: 'After a ground dash hits, tap \ue602 again.\nRecall into a rising talon rake.\nResistant foes: short pursuit. \ue604 exits.'}


def verify_arm_scope(old, new, data):
    """Refuse any existing-ARM edit outside hooks and the allocator contract."""
    old_end, new_end = len(old)-36, len(new)-36
    growth = new_end-old_end
    if growth <= 0 or growth % 0x1000:
        raise ValueError('Unexpected Rundown autoload allocation size')
    allowed = set()
    for site, _, _ in HOOKS:
        allowed.update(range(site-kit.BASE, site-kit.BASE+4))
    allowed.update(range(kit.TABLE_POINTERS, kit.TABLE_POINTERS+8))
    allowed.update(range(kit.ARENA_LOWER, kit.ARENA_LOWER+4))
    allowed.update(range(oscorp_resources.COUNT_OFFSET, oscorp_resources.COUNT_OFFSET+4))
    if any(old[i] != new[i] and i not in allowed for i in range(old_end)):
        raise ValueError('Unexpected existing ARM9 byte changed')
    if w.u32(new, oscorp_resources.COUNT_OFFSET) != w.u32(old, oscorp_resources.COUNT_OFFSET) + len(art.NAMES):
        raise ValueError('Unexpected resource count')
    if old[old_end:old_end+24] != new[new_end:new_end+24]:
        raise ValueError('Autoload trailer changed')
    old_table = struct.unpack_from('<3I', old, old_end+24)
    new_table = struct.unpack_from('<3I', new, new_end+24)
    if new_table != (old_table[0], old_table[1]+growth, old_table[2]):
        raise ValueError('Unexpected autoload table relocation')
    data = bytes(data)
    if len(data) > growth or new[old_end:new_end] != data + bytes(growth-len(data)):
        raise ValueError('Unexpected Rundown code block or allocation padding')
    return dict(existing_hook_words=len(HOOKS),
                allocator_offsets=[kit.TABLE_POINTERS, kit.ARENA_LOWER],
                resource_count_offset=oscorp_resources.COUNT_OFFSET,
                allocation_bytes=growth, previous_autoload_trailer_unchanged=True)


def apply_rom(rom):
    if w.sha256(rom) != PARENT['rom_sha256']:
        raise ValueError('Rundown requires exact v0.43.0')
    header = w.parse_header(rom)
    arm = rom[header['arm9_offset']:header['arm9_offset'] + header['arm9_size']]
    if w.sha256(arm) != PARENT['arm9_sha256']:
        raise ValueError('Unexpected v0.43.0 ARM9')
    names, blobs = spider2099.resources(rom)
    before = tuple(blobs)
    parents = AnimationRig.parse(blobs[names.index('spd.nsbmd')]).parents
    extras = art.resources(names, blobs, parents)
    import mod
    _, clean, manifest = mod.load_clean()
    for name in ('American.strings', 'English.strings'):
        index = names.index(name)
        entry = next(e for e in manifest['entries'] if e['name'] == name)
        slots = StringSlots(clean[entry['offset']:entry['offset'] + entry['size']])
        if any(decode_grown(blobs[index], i) != value for i, value in PARENT_TEXT.items()):
            raise ValueError(f'Unexpected parent text in {name}')
        raw = slots.grown(blobs[index], TEXT)
        blobs[index] = raw + bytes((len(before[index]) - len(raw)) % 4)
    names, blobs = oscorp_resources.append_resources(names, blobs, extras)
    changed = [name for name, old, new in zip(names, before, blobs) if old != new]
    if set(changed) != {'American.strings', 'English.strings', 'GlobFiles.txt'}:
        raise ValueError('Unexpected Rundown resource scope')
    rt = midnight_voltage.Runtime.__new__(midnight_voltage.Runtime)
    rt.rom, rt.header, rt.arm, rt.new = rom, header, arm, bytearray(arm)
    rt.end, rt.data = len(arm) - 36, bytearray()
    rt.start = kit.TARGET + rt.end - kit.SOURCE
    if not HOOKS or STATE_BYTES <= 0:
        raise ValueError('Rundown runtime interface is not yet configured')
    state = rt.alloc(bytes(STATE_BYTES))
    start = rt.alloc()
    source = Path(__file__).with_suffix('.s').read_text(encoding='utf-8')
    values = {'STATE': state, 'OLD_TRANSITION': target(*HOOKS[0][:2]),
              'OLD_HIT': target(*HOOKS[1][:2]), 'OLD_THINK': target(*HOOKS[2][:2]),
              'OLD_UPDATE': target(*HOOKS[3][:2]),
              'OLD_CONTACT': target(*HOOKS[4][:2]),
              'OLD_ANIMATION': target(*HOOKS[5][:2]),
              'START_SCA': names.index(art.NAMES[0]), 'RUN_SCA': names.index(art.NAMES[1]),
              'IMPACT_SCA': names.index(art.NAMES[2])}
    for key, value in values.items():
        source = source.replace(key, f'0x{value:08x}')
    rt.data.extend(assembled(source, start))
    for i, (site, expected, link) in enumerate(HOOKS):
        if w.u32(arm, site-kit.BASE) != expected:
            raise ValueError(f'Unexpected Rundown hook at {site:#x}')
        rt.hook(site, start + 4*i, link=link)
    if w.u32(arm, oscorp_resources.COUNT_OFFSET) != len(before):
        raise ValueError('Unexpected parent resource count')
    struct.pack_into('<I', rt.new, oscorp_resources.COUNT_OFFSET, len(names))
    result = rt.finish()
    header = w.parse_header(result)
    packed = w.pack_glob(names, blobs)
    entries = w.nitrofs_entries(result)
    glob = next(e for e in entries if e['name'] == 'Glob.bin')
    growth = w.align_up(len(packed) - glob['size'])
    if (growth <= 0 or header['used_rom_size'] + growth > len(result)
            or any(value not in (0, 255) for value in result[-growth:])):
        raise ValueError('Insufficient verified cart padding for Rundown')
    staged = bytearray(result[:glob['end']] + bytes(growth) + result[glob['end']:-growth])
    for entry in entries:
        if entry['start'] >= glob['end']:
            struct.pack_into('<2I', staged, header['fat_offset'] + entry['id'] * 8,
                             entry['start'] + growth, entry['end'] + growth)
    struct.pack_into('<I', staged, 0x80, header['used_rom_size'] + growth)
    struct.pack_into('<H', staged, 0x15e, w.crc16(staged[:0x15e]))
    result = w.rebuild_rom(bytes(staged), {'Glob.bin': packed})
    checked = w.validate_rom(result, target=True)
    h = checked['header']
    out_arm = result[h['arm9_offset']:h['arm9_offset']+h['arm9_size']]
    scope = verify_arm_scope(arm, out_arm, rt.data)
    report = dict(version=VERSION, parent_sha256=PARENT['rom_sha256'],
                  rom_sha256=w.sha256(result), arm9_sha256=w.sha256(out_arm),
                  modified_resources=changed, added_resources=list(extras), arm9_scope=scope,
                  nitrofs_relocation_bytes=growth, runtime=dict(state=state, entry=start, values=values,
                  bytes=len(rt.data)-STATE_BYTES, hooks=[dict(site=s, old=e, link=link) for s,e,link in HOOKS]),
                  ownership=dict(event=329, bit=20, record_unchanged=True))
    pin = release_info.PROFILE_INFO.get('tasm-v'+VERSION, {})
    for key in ('rom_sha256', 'arm9_sha256'):
        if pin.get(key) and pin[key] != report[key]:
            raise ValueError('Rundown differs from immutable release pin')
    return result, report


def generate(output):
    if not output.resolve().is_relative_to((ROOT / 'build').resolve()):
        raise ValueError('Candidates belong in build/')
    result, report = apply_rom(PARENT_PATH.read_bytes())
    path = output / 'Versioned.nds'
    validation = w.validate_rom(result, target=True)
    glob = next(e for e in validation['nitrofs'] if e['name'] == 'Glob.bin')
    meta = json.loads(PARENT_PATH.with_suffix('.build.json').read_text(encoding='utf-8'))
    meta.update(rundown=report, release_version=VERSION, release_date=DATE,
                output=str(path.resolve()), output_rom_sha256=report['rom_sha256'],
                output_glob_sha256=w.sha256(result[glob['start']:glob['end']]),
                rom_size=len(result), used_rom_size=validation['header']['used_rom_size'],
                nitrofs=validation['nitrofs'], header_crc16=validation['header']['header_crc16'],
                verified_resource_count=w.u32(result, validation['header']['arm9_offset'] + oscorp_resources.COUNT_OFFSET))
    w.atomic_write(path, result, sources=(PARENT_PATH,))
    w.write_json(path.with_suffix('.build.json'), meta)
    recipe = json.loads((PARENT_PATH.parent / 'gameplay_profile.json').read_text(encoding='utf-8'))
    if recipe.get('profile') != 'tasm-v0.43.0' or recipe.get('release_version') != '0.43.0':
        raise ValueError('Unexpected retained parent recipe')
    recipe.update(profile='tasm-v'+VERSION, release_version=VERSION)
    w.write_json(output / 'gameplay_profile.json', recipe)
    w.write_json(output / 'changes.json', report)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    print(generate(parser.parse_args().out))
