"""Isolated copied-battery Talon Line native ground-string observations."""

import argparse
import ctypes as ct
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import playtest, talon_pounce_lab as p, wos_tool as w


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--bit23", type=int, choices=(0, 1), default=1)
    ap.add_argument("--bit24", type=int, choices=(0, 1), default=0)
    ap.add_argument("--back", action="store_true")
    ap.add_argument("--rear-victim", action="store_true")
    ap.add_argument(
        "--rear-target",
        action="store_true",
        help="stage a distinct light target behind the player at setup",
    )
    ap.add_argument("--fourth", type=int, default=172)
    ap.add_argument("--fifth", type=int, default=200)
    ap.add_argument("--rear-stage-frame", type=int, default=40)
    ap.add_argument("--rear-distance", type=float, default=3.0)
    ap.add_argument(
        "--control", choices=("string", "pursuit", "cancel"), default="string"
    )
    ap.add_argument("--cancel-at", type=int, default=190)
    ap.add_argument("--capture", action="store_true")
    ap.add_argument("--capture-start", type=int, default=36)
    ap.add_argument("--capture-end", type=int, default=300)
    a = ap.parse_args()
    if not 0 <= a.capture_start <= a.capture_end < 310:
        ap.error("capture range must lie within frames 0–309")
    if not 40 <= a.rear_stage_frame < 310:
        ap.error("rear stage frame must lie within frames 40–309")
    if not math.isfinite(a.rear_distance) or a.rear_distance <= 0:
        ap.error("rear distance must be finite and positive")
    if not a.out.resolve().is_relative_to((ROOT / "work").resolve()):
        ap.error("--out must be a new directory under work/")
    a.out.mkdir(parents=True, exist_ok=False)
    meta = json.loads(a.rom.with_suffix(".build.json").read_text(encoding="utf-8"))
    digest = w.sha256(a.rom.read_bytes())
    if meta.get("output_rom_sha256") != digest:
        raise ValueError("ROM hash does not match adjacent build metadata")
    route = ROOT / "build" / "boot-tests" / f"{a.rom.stem}-{digest[:8]}" / a.tag
    if route.exists():
        raise ValueError(f"Runner tag already exists: {route}")
    source_battery = playtest.current_save()
    original = p.k._run
    details = []
    diagnostic_hits = []
    private_state = []
    actual_inputs = []
    victim = []
    rear = []
    rear_rows = []

    def execute(candidate, tag, inputs, **kw):
        inputs[:] = [
            p.press(33, 37, "Right"),
            p.press(40, 43, "Y"),
            p.press(79, 82, "Y"),
        ]
        if a.control == "pursuit":
            inputs.extend([p.press(100, 111, "R"), p.press(112, 115, "Y")])
        else:
            inputs.extend(
                [p.press(120, 123, "Y"), p.press(a.fourth, a.fourth + 3, "Y")]
            )
            if a.control == "cancel":
                inputs.append(p.press(a.cancel_at, a.cancel_at + 3, "R"))
            else:
                inputs.append(
                    p.press(a.fifth, a.fifth + 3, *(["Left", "Y"] if a.back else ["Y"]))
                )
        kw["frames"] = 310
        actual_inputs[:] = inputs
        if a.capture:
            kw["caps"] = range(a.capture_start, a.capture_end + 1)
        mask = (1 << 23) | (1 << 24)
        kw["bits"] = (kw["bits"] & ~mask) | (a.bit23 << 23) | (a.bit24 << 24) | 0x280
        kw["clear"] = (kw["clear"] & ~mask) | (mask & ~kw["bits"])
        prior = kw["extra_hook"]

        def observe(f, lib):
            prior(f, lib)
            if f == 40:
                ptr, ram = p.k.ram_of(lib)
                enemies = p.k.enemies(ram)
                if len(enemies) < 2:
                    raise ValueError("Training victim unavailable at frame 40")
                actor = enemies[1]["actor"]
                victim.append(actor)
                ct.memmove(ptr + actor - p.BASE + 0x44, struct.pack("<I", 0x20000), 4)
                if a.rear_target:
                    other = enemies[0]
                    if other["actor"] == actor:
                        raise ValueError("Rear target must differ from front target")
                    rear.append(other["actor"])
                    other_offset = other["actor"] - p.BASE
                    ct.memmove(ptr + other_offset + 0x44, struct.pack("<I", 0x20000), 4)
                if a.rear_victim:
                    player = p.k.p.sample(ram)
                    motion = w.u32(ram, actor - p.BASE + 0x30) - p.BASE
                    x, y = player["position_q12_candidate"]
                    p.k.teleport(ptr, ram, motion, x - 5 * p.UNIT, y + p.UNIT)
            if rear and f == a.rear_stage_frame:
                ptr, ram = p.k.ram_of(lib)
                other_motion = w.u32(ram, rear[0] - p.BASE + 0x30) - p.BASE
                x, y = p.k.p.sample(ram)["position_q12_candidate"]
                p.k.teleport(ptr, ram, other_motion, x - int(a.rear_distance * p.UNIT), y + p.UNIT)
            if f >= 40 and victim:
                _, ram = p.k.ram_of(lib)
                offset = victim[0] - p.BASE
                motion = w.u32(ram, offset + 0x30)
                victim_controller = w.u32(ram, motion - p.BASE + 0x1F8)
                victim_ctl_offset = victim_controller - p.BASE
                if not 0 <= victim_ctl_offset <= len(ram) - 0x48:
                    raise ValueError("Invalid victim controller pointer")
                player = p.k.p.sample(ram)
                controller = player["controller"]["address"] - p.BASE
                player_motion = player["motion_address"] - p.BASE
                queue_storage = w.u32(ram, controller + 0x30) - p.BASE
                if not 0 <= queue_storage <= len(ram) - 0x100:
                    raise ValueError("Invalid native input queue storage")
                registry = p.k.KIT_STATE - p.BASE + 0x20
                entries = [
                    struct.unpack_from("<IiiI", ram, registry + 16 * i)
                    for i in range(12)
                ]
                details.append(
                    dict(
                        frame=f,
                        actor=victim[0],
                        vtable=w.u32(ram, offset),
                        config=w.u32(ram, offset + 0x40),
                        motion=motion,
                        motion_owner=w.u32(ram, motion - p.BASE),
                        victim_controller=victim_controller,
                        victim_controller_owner=w.u32(ram, victim_ctl_offset + 0x44),
                        victim_controller_state=w.u32(ram, victim_ctl_offset + 0x14),
                        victim_controller_weak=w.u32(ram, victim_ctl_offset + 0x34),
                        victim_velocity=struct.unpack_from("<2i", ram, offset + 0x18),
                        victim_floor=struct.unpack_from(
                            "<i", ram, motion - p.BASE + 0x2AC
                        )[0],
                        node_timer=ram[controller + 0x90],
                        controller_updates=w.u32(ram, controller + 0x08),
                        player_motion_facing=w.u32(ram, player_motion + 0x180),
                        queue_raw=ram[controller + 0x28 : controller + 0x44].hex(),
                        queue_storage=ram[queue_storage : queue_storage + 0x100].hex(),
                        registry=[entry for entry in entries if entry[0] == victim[0]],
                    )
                )
                if rear:
                    matches = [e for e in p.k.enemies(ram) if e["actor"] == rear[0]]
                    rear_offset = rear[0] - p.BASE
                    rear_motion = w.u32(ram, rear_offset + 0x30) - p.BASE
                    rear_controller = w.u32(ram, rear_motion + 0x1F8) - p.BASE
                    if not 0 <= rear_controller <= len(ram) - 0x48:
                        raise ValueError("Invalid rear controller pointer")
                    rear_rows.append(
                        dict(
                            frame=f,
                            target=matches[0] if matches else None,
                            config=w.u32(ram, rear_offset + 0x40),
                            floor=struct.unpack_from("<i", ram, rear_motion + 0x2AC)[0],
                            controller_owner=w.u32(ram, rear_controller + 0x44),
                        )
                    )
                if "pursuit_probe_state" in meta:
                    probe = meta["pursuit_probe_state"] - p.BASE
                    count = min(w.u32(ram, probe), 32)
                    diagnostic_hits[:] = [
                        struct.unpack_from("<6I", ram, probe + 4 + 24 * i)
                        for i in range(count)
                    ]
                runtime = meta.get("talon_line", {}).get("runtime", {})
                state = runtime.get("state", runtime.get("values", {}).get("STATE"))
                if state is not None:
                    state_offset = state - p.BASE
                    if not 0 <= state_offset <= len(ram) - 64:
                        raise ValueError("Invalid Talon Line runtime state pointer")
                    private_state.append(
                        (f, struct.unpack_from("<16I", ram, state_offset))
                    )

        kw["extra_hook"] = observe
        return original(candidate, tag, inputs, **kw)

    p.k._run = execute
    try:
        report = p.training(
            argparse.Namespace(
                out=a.out, case="taps", rom=a.rom, tag=a.tag, capture=a.capture
            ),
            meta,
            digest,
        )
    finally:
        p.k._run = original
    fixture_checks = report.pop("checks")
    report.pop("passed", None)
    rows = report["rows"]
    contacts = [
        dict(
            frame=f,
            node=rows[f]["node"],
            action=rows[f]["act"],
            clock=rows[f]["clock"],
            hp=rows[f]["foe"]["hp"],
        )
        for f in report["contacts"]
    ]
    report.update(
        bit23=a.bit23,
        bit24=a.bit24,
        back=a.back,
        rear_victim=a.rear_victim,
        rear_target=a.rear_target,
        rear_stage_frame=a.rear_stage_frame,
        rear_distance=a.rear_distance,
        rear_rows=rear_rows,
        fourth=a.fourth,
        fifth=a.fifth,
        control=a.control,
        capture_range=[a.capture_start, a.capture_end] if a.capture else None,
        cancel_at=a.cancel_at if a.control == "cancel" else None,
        inputs=actual_inputs,
        victim_details=details,
        diagnostic_hits=diagnostic_hits,
        private_state=private_state,
        fixture_checks=fixture_checks,
        target_contacts=contacts,
        source_battery=str(source_battery),
        drag_state="No drag phase is instrumented; inspect victim motion and reaction.",
        limits=report["limits"]
        + " Target HP raised to 0x20000 in disposable RAM. Input timings are in case metadata."
        + (
            " A distinct rear target was staged once in disposable RAM and then ran native AI."
            if a.rear_target
            else ""
        ),
    )
    events = []
    last = None
    for r in rows:
        key = (r["st"], r["act"], r["node"])
        if key != last:
            events.append((r["f"], *key, r["clock"], r.get("foe", {}).get("hp")))
            last = key
    report["action_order"] = events
    report["node_contact_counts"] = {
        str(node): sum(contact["node"] == node for contact in contacts)
        for node in sorted({contact["node"] for contact in contacts})
    }
    w.write_json(a.out / "result.json", report)
    print(
        json.dumps(
            dict(
                rom=report["rom_sha256"],
                battery=report["battery_sha256"],
                fixture_checks=fixture_checks,
                contacts=report["contacts"],
                events=events,
                result=str(a.out / "result.json"),
            )
        )
    )


if __name__ == "__main__":
    main()
