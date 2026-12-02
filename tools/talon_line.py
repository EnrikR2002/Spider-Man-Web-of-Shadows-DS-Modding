"""Build a private Talon Line probe from the exact published v0.44.0 ROM.

This is an unversioned research candidate, not a release or an installer. It
never writes the installed ROM, launcher, save, active recipe or release pins.
"""

import argparse
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import midnight_voltage, oscorp_resources, release_info, spider2099
from tools import talon_line_art as art, tasm_kit as kit, wos_tool as w
from tools.animation_rig import AnimationRig
from tools.crane_arm import assembled
from tools.crane_row import target
from tools.qol_suits_menu import StringSlots, decode_grown

PARENT = release_info.PROFILE_INFO["tasm-v0.44.0"]
PARENT_PATH = ROOT / "build/version-0.44.0-final/Versioned.nds"
HOOKS = (
    (0x02070484, 0xEA04297A, False),
    (0x02078628, 0xEA040910, False),
    (0x020B4888, 0xEA031876, False),
    (0x020B54C8, 0xE3550000, False),
    (0x02073B60, 0xEA041BC1, False),
    (0x020B6BC4, 0xE28DD030, False),
    (0x020B5694, 0xE1D809D3, False),
    (0x0207862C, 0xEA04090C, False),
)
STATE_BYTES = 112
PARTS = ("Line", "Hook", "Back", "Heavy")
VERSION = "0.45.0"
PARENT_TEXT = {
    50: "TASM v0.44.0\nPress a button to start",
    74: "Options v0.44.0",
    213: "Black Widowmaker",
    214: "Black Widowmaker (Combo)",
    215: "Black suit combo: \ue601, \ue601, \ue601, pause, \ue601, \ue601.",
    218: "Requires Black Widowmaker.\nExtend its combo with more hits.",
}
TEXT = {
    50: f"TASM v{VERSION}\nPress a button to start",
    74: f"Options v{VERSION}",
    213: "Talon Line",
    214: "Talon Line (Combo)",
    215: "Black suit: \ue601, \ue601, \ue601, pause, \ue601, \ue601.\nBack on the last hit hooks behind.",
    218: "Requires Talon Line.\nExtend its combo with more hits.",
}
HOOK_KIND = 0x1C  # Observed accepted native node10/action67 contact.


def route_records(names, parts=PARTS):
    """Pack private triplets in explicit order; optional routes stay unbound."""
    if len(set(parts)) != len(parts) or any(part not in art.PARTS for part in parts):
        raise ValueError("Unknown or duplicate Talon Line route")
    if len(set(names)) != len(names):
        raise ValueError("Resource names must be unique")
    return b"".join(
        struct.pack(
            "<3I",
            *(names.index(f"zz_TL_{part}.{ext}") for ext in ("sca", "gmb", "gab")),
        )
        for part in parts
    )


def verify_arm_scope(old, new, data, added_count):
    old_end, new_end = len(old) - 36, len(new) - 36
    growth = new_end - old_end
    if growth <= 0 or growth % 0x1000:
        raise ValueError("Unexpected autoload growth")
    allowed = set()
    for site, _, _ in HOOKS:
        allowed.update(range(site - kit.BASE, site - kit.BASE + 4))
    allowed.update(range(kit.TABLE_POINTERS, kit.TABLE_POINTERS + 8))
    allowed.update(range(kit.ARENA_LOWER, kit.ARENA_LOWER + 4))
    allowed.update(
        range(oscorp_resources.COUNT_OFFSET, oscorp_resources.COUNT_OFFSET + 4)
    )
    if any(old[i] != new[i] and i not in allowed for i in range(old_end)):
        raise ValueError("Unexpected existing ARM9 edit")
    if (
        w.u32(new, oscorp_resources.COUNT_OFFSET)
        != w.u32(old, oscorp_resources.COUNT_OFFSET) + added_count
    ):
        raise ValueError("Unexpected appended resource count")
    if old[old_end : old_end + 24] != new[new_end : new_end + 24]:
        raise ValueError("Autoload trailer changed")
    table = struct.unpack_from("<3I", old, old_end + 24)
    if struct.unpack_from("<3I", new, new_end + 24) != (
        table[0],
        table[1] + growth,
        table[2],
    ):
        raise ValueError("Unexpected autoload table")
    if new[old_end:new_end] != bytes(data) + bytes(growth - len(data)):
        raise ValueError("Unexpected new ARM9 payload")
    return {"allocation_bytes": growth, "existing_hooks": len(HOOKS)}


def apply_rom(rom, *, source_path=None):
    if w.sha256(rom) != PARENT["rom_sha256"]:
        raise ValueError("Talon Line requires the exact published v0.44.0 ROM")
    header = w.parse_header(rom)
    arm = rom[header["arm9_offset"] : header["arm9_offset"] + header["arm9_size"]]
    if w.sha256(arm) != PARENT["arm9_sha256"]:
        raise ValueError("Unexpected v0.44.0 ARM9")
    meta = json.loads(
        PARENT_PATH.with_suffix(".build.json").read_text(encoding="utf-8")
    )
    if meta["output_rom_sha256"] != PARENT["rom_sha256"]:
        raise ValueError("Parent metadata does not identify the published ROM")
    names, blobs = spider2099.resources(rom)
    before = tuple(blobs)
    import mod

    _, clean, manifest = mod.load_clean()
    for name in ("American.strings", "English.strings"):
        index = names.index(name)
        entry = next(e for e in manifest["entries"] if e["name"] == name)
        if any(
            decode_grown(blobs[index], i) != value for i, value in PARENT_TEXT.items()
        ):
            raise ValueError(f"Unexpected parent text in {name}")
        raw = StringSlots(
            clean[entry["offset"] : entry["offset"] + entry["size"]]
        ).grown(blobs[index], TEXT)
        blobs[index] = raw + bytes((len(before[index]) - len(raw)) % 4)
    parents = AnimationRig.parse(blobs[names.index("spd.nsbmd")]).parents
    extras = art.resources(names, blobs, parents, parts=PARTS)
    names, blobs = oscorp_resources.append_resources(names, blobs, extras)
    changed = [name for name, a, b in zip(names, before, blobs) if a != b]
    if set(changed) != {"GlobFiles.txt", "American.strings", "English.strings"}:
        raise ValueError("Unexpected existing resource changed")
    rt = midnight_voltage.Runtime.__new__(midnight_voltage.Runtime)
    rt.rom, rt.header, rt.arm, rt.new = rom, header, arm, bytearray(arm)
    rt.end, rt.data = len(arm) - 36, bytearray()
    rt.start = kit.TARGET + rt.end - kit.SOURCE
    state = rt.alloc(bytes(STATE_BYTES))
    routes = rt.alloc(route_records(names))
    entry = rt.alloc()
    values = {
        "ROUTES": routes,
        "STATE": state,
        "OLD_THINK": target(*HOOKS[2][:2]),
        "OLD_HIT": target(*HOOKS[7][:2]),
        "OLD_UPDATE": target(*HOOKS[4][:2]),
        "OLD_ANIMATION": target(*HOOKS[0][:2]),
        "OLD_CONTACT": target(*HOOKS[1][:2]),
        "HOOK_KIND": HOOK_KIND,
    }
    source = (source_path or Path(__file__).with_suffix(".s")).read_text(
        encoding="utf-8"
    )
    for key in sorted(values, key=len, reverse=True):
        source = source.replace(key, f"0x{values[key]:08x}")
    rt.data.extend(assembled(source, entry))
    for i, (site, expected, link) in enumerate(HOOKS):
        if w.u32(arm, site - kit.BASE) != expected:
            raise ValueError(f"Unexpected hook at {site:#x}")
        rt.hook(site, entry + 4 * i, link=link)
    if w.u32(arm, oscorp_resources.COUNT_OFFSET) != len(before):
        raise ValueError("Unexpected parent resource count")
    struct.pack_into("<I", rt.new, oscorp_resources.COUNT_OFFSET, len(names))
    result = rt.finish()
    header = w.parse_header(result)
    packed = w.pack_glob(names, blobs)
    entries = w.nitrofs_entries(result)
    glob = next(e for e in entries if e["name"] == "Glob.bin")
    growth = w.align_up(len(packed) - glob["size"])
    if (
        growth <= 0
        or header["used_rom_size"] + growth > len(result)
        or any(value not in (0, 255) for value in result[-growth:])
    ):
        raise ValueError("Insufficient verified cart padding")
    staged = bytearray(
        result[: glob["end"]] + bytes(growth) + result[glob["end"] : -growth]
    )
    for e in entries:
        if e["start"] >= glob["end"]:
            struct.pack_into(
                "<2I",
                staged,
                header["fat_offset"] + e["id"] * 8,
                e["start"] + growth,
                e["end"] + growth,
            )
    struct.pack_into("<I", staged, 0x80, header["used_rom_size"] + growth)
    struct.pack_into("<H", staged, 0x15E, w.crc16(staged[:0x15E]))
    result = w.rebuild_rom(bytes(staged), {"Glob.bin": packed})
    checked = w.validate_rom(result, target=True)
    h = checked["header"]
    out_arm = result[h["arm9_offset"] : h["arm9_offset"] + h["arm9_size"]]
    scope = verify_arm_scope(arm, out_arm, rt.data, len(extras))
    report = dict(
        version=VERSION,
        parent_sha256=PARENT["rom_sha256"],
        rom_sha256=w.sha256(result),
        arm9_sha256=w.sha256(out_arm),
        modified_resources=changed,
        added_resources=list(extras),
        arm9_scope=scope,
        nitrofs_relocation_bytes=growth,
        runtime=dict(
            routes=routes,
            state=state,
            entry=entry,
            values=values,
            hooks=[dict(site=s, old=e, link=link) for s, e, link in HOOKS],
        ),
        research_only=True,
    )
    pin = release_info.PROFILE_INFO.get("tasm-v" + VERSION, {})
    for key in ("rom_sha256", "arm9_sha256"):
        if pin.get(key) and pin[key] != report[key]:
            raise ValueError("Talon Line differs from immutable release pin")
    return result, report


def candidate_metadata(result, report, path):
    """Carry parent runtime addresses into a clearly labelled private sidecar."""
    if w.sha256(result) != report["rom_sha256"]:
        raise ValueError("Candidate does not match its report")
    meta = json.loads(
        PARENT_PATH.with_suffix(".build.json").read_text(encoding="utf-8")
    )
    if meta["output_rom_sha256"] != PARENT["rom_sha256"]:
        raise ValueError("Parent metadata does not identify the published ROM")
    header = w.parse_header(result)
    arm = result[header["arm9_offset"] : header["arm9_offset"] + header["arm9_size"]]
    if w.sha256(arm) != report["arm9_sha256"]:
        raise ValueError("Candidate ARM9 does not match its report")
    entries = w.nitrofs_entries(result)
    glob = next(e for e in entries if e["name"] == "Glob.bin")
    meta.update(
        output=str(path.resolve()),
        output_rom_sha256=report["rom_sha256"],
        output_glob_sha256=w.sha256(result[glob["start"] : glob["end"]]),
        research_only=True,
        release_version=VERSION,
        release_date="2026-12-02",
        output_arm9_sha256=report["arm9_sha256"],
        rom_size=len(result),
        used_rom_size=header["used_rom_size"],
        header_crc16=header["header_crc16"],
        nitrofs=entries,
        verified_resource_count=w.u32(arm, oscorp_resources.COUNT_OFFSET),
        talon_line=report,
    )
    return meta


def generate(output, *, source_path=None):
    output = output.resolve()
    root = (ROOT / "work/talon-line-candidates").resolve()
    if not output.is_relative_to(root) or output == root or output.exists():
        raise ValueError("Choose a new directory under work/talon-line-candidates/")
    result, report = apply_rom(PARENT_PATH.read_bytes(), source_path=source_path)
    output.mkdir(parents=True, exist_ok=False)
    path = output / "Candidate.nds"
    w.atomic_write(path, result, sources=(PARENT_PATH,))
    w.write_json(output / "candidate.json", report)
    w.write_json(
        path.with_suffix(".build.json"), candidate_metadata(result, report, path)
    )
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="Frozen research assembly snapshot")
    args = parser.parse_args()
    print(generate(args.out, source_path=args.source))
