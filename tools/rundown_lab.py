"""Reproduce Rundown real-input observations using a fresh copied player battery.

Outputs require a new directory under work/. Instrumentation records private state,
not the receiver's private hit kind. Fixtures and production ROMs are identified.
"""

import argparse
import ctypes as ct
import json
import os
from pathlib import Path
import struct
import sys
import uuid
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import kit_lab as k, vortex_forge_lab as v, wos_tool as w, owned_player_lab


def checked_offset(ram, address, size, name):
    offset = address - k.p.BASE
    if address % 4 or offset < 0 or offset + size > len(ram):
        raise ValueError(f"Invalid {name} address: {address:#x}")
    return offset


def stats_offset(ram):
    pointer_at = checked_offset(ram, k.STATS_POINTER, 4, "stats pointer slot")
    return checked_offset(ram, w.u32(ram, pointer_at), 0x44, "stats")


def timed_callback(callback, timing):
    def wrapped(*args):
        start = time.perf_counter()
        try:
            return callback(*args)
        finally:
            timing["calls"] += 1
            timing["seconds"] += time.perf_counter() - start

    return wrapped


def make_receiver_probe(source, out, metadata):
    """Build the known receiver observer with an exact instruction preimage."""
    from tools import tasm_kit as kit, midnight_voltage, crane_row
    from tools.chapter_renewal_combat import asm

    raw = source.read_bytes()
    header = w.parse_header(raw)
    arm = raw[header["arm9_offset"] : header["arm9_offset"] + header["arm9_size"]]
    site = 0x217B138
    offset = kit.SOURCE + site - kit.TARGET
    if arm[offset : offset + 8] != bytes.fromhex("10808de564808de5"):
        raise ValueError("Receiver observer instruction preimage changed")
    state = metadata["rundown"]["runtime"]["state"]
    runtime = midnight_voltage.Runtime.__new__(midnight_voltage.Runtime)
    runtime.rom, runtime.header, runtime.arm, runtime.new = (
        raw,
        header,
        arm,
        bytearray(arm),
    )
    runtime.end = len(arm) - 36
    runtime.start = kit.TARGET + runtime.end - kit.SOURCE
    runtime.data = bytearray()
    at = runtime.alloc()
    code = f"""push {{r0,lr}}
 ldr r0,=0x{state:x}
 str r8,[r0,#60]
 pop {{r0,lr}}
 str r8,[sp,#0x10]
 b #0x{site+4:x}"""
    runtime.data.extend(asm(code, at))
    struct.pack_into("<I", runtime.new, offset, crane_row.branch(site, at))
    probe = runtime.finish()
    expected = "4c41c6348bb81506e8526cbe72891bb9bd469be303b4b16d86faac5e66aef334"
    if w.sha256(probe) != expected:
        raise ValueError("Receiver observer hash changed")
    path = out / "ReceiverProbe.nds"
    w.atomic_write(path, probe, sources=(source,))
    w.write_json(path.with_suffix(".build.json"), metadata)
    return path, expected


def verdict(case, rows):
    """Return independent case assertions from recorded samples, never harness verdicts."""
    if not rows:
        return {"samples": False}
    if case == "light":
        drops = []
        for previous, current in zip(rows, rows[1:]):
            before = {e["actor"]: e for e in previous["enemies"] if e["hp"] > 0}
            for enemy in current["enemies"]:
                old = before.get(enemy["actor"])
                if old and 0 < enemy["hp"] < old["hp"]:
                    drops.append((current, enemy, old))
        sequences = []
        for i in range(len(drops) - 2):
            trio = drops[i : i + 3]
            actor = trio[0][1]["actor"]
            if all(
                e["actor"] == actor and row["private"][3] == actor for row, e, _ in trio
            ) and [row["private"][4] for row, _, _ in trio] == [0, 1, 2]:
                sequences.append(trio)
        if not sequences:
            return {
                "aligned_same_target_contacts": False,
                "inputs": False,
                "knockdown_after_final": False,
            }
        trio = sequences[0]
        frames = [x[0]["frame"] for x in trio]
        inputs = [
            any("A" in r["buttons"] for r in rows if lo <= r["frame"] < hi)
            for lo, hi in [
                (frames[0] - 40, frames[0]),
                (frames[0], frames[1]),
                (frames[1], frames[2]),
            ]
        ]
        actor = trio[0][1]["actor"]
        knocked = any(
            e["actor"] == actor and e["state"] in (48, 49)
            for row in rows
            if row["frame"] > frames[2]
            for e in row["enemies"]
        )
        return {
            "aligned_same_target_contacts": True,
            "inputs": all(inputs),
            "knockdown_after_final": knocked
            and trio[0][2]["state"] not in (41, 48, 49),
        }
    if case == "cancel":
        triggered = [r for r in rows if "R" in r["buttons"] and r["private"][4] == 1]
        if not triggered:
            return {"linked_r_input": False, "native_evade_and_clear": False}
        after = [r for r in rows if r["frame"] > triggered[0]["frame"]]
        evade = next((r for r in after if r["state"] == 57), None)
        return {
            "linked_r_input": True,
            "native_evade_and_clear": bool(evade)
            and any(
                not r["private"][0] and not r["private"][5]
                for r in after
                if r["frame"] >= evade["frame"]
            ),
        }
    if case == "pier":
        after = [r for r in rows if r["flag"]]
        return {
            "correct_room": all(r["room"] == 35 for r in rows),
            "flag_initially_clear": not rows[0]["flag"],
            "native_dash": any(
                r["state"] in (2, 3, 44) and r["black"] and not r["flag"] for r in rows
            ),
            "wall_callback": bool(after),
            "post_callback_a": bool(after)
            and any("A" in r["buttons"] for r in after[1:]),
            "prop_only_no_chain": bool(after)
            and all(not any(r["private"][i] for i in (0, 4, 5)) for r in after),
        }
    if case == "heavy":
        drops = []
        for previous, current in zip(rows, rows[1:]):
            before = {e["actor"]: e for e in previous["enemies"] if e["hp"] > 0}
            for enemy in current["enemies"]:
                old = before.get(enemy["actor"])
                if old and 0 < enemy["hp"] < old["hp"]:
                    drops.append((current, enemy["actor"]))
        contacts = [
            (row, actor)
            for row, actor in drops
            if row["private"][3] == actor
            and row["private"][5] == 2
            and row["private"][4] == 1
            and row["private"][14]
            and row["state"] == 44
        ]
        recovery = []
        actor = None
        contact_index = -1
        if contacts:
            contact, actor = contacts[0]
            contact_index = rows.index(contact)
            for row in rows[contact_index:]:
                if row["state"] != 44:
                    break
                recovery.append(row)
        same_drops = [
            row
            for row, target in drops
            if target == actor
            and contacts
            and 0 <= contacts[0][0]["frame"] - row["frame"] <= 60
        ]
        opening = (
            next(
                (
                    row
                    for row in reversed(same_drops)
                    if row["frame"] < contacts[0][0]["frame"]
                    and row["private"][4] == 0
                    and row["private"][3] == actor
                ),
                None,
            )
            if contacts
            else None
        )
        prior_opening = bool(opening) and all(
            row["private"][3] == actor and row["private"][4] in (0, 1)
            for row in rows
            if opening["frame"] <= row["frame"] <= contacts[0][0]["frame"]
        )
        later_links = (
            [
                row
                for row, target in drops
                if target == actor
                and contacts[0][0]["frame"]
                < row["frame"]
                <= rows[min(contact_index + len(recovery), len(rows) - 1)]["frame"]
            ]
            if contacts
            else []
        )
        return {
            "same_boss_two_hp_drops": len(same_drops) >= 2 and prior_opening,
            "linked_accepted_stagger": bool(contacts),
            "no_extra_damage_during_recovery": bool(contacts) and not later_links,
            "impact_recovery_observed": len(recovery) >= 5
            and all(
                b["frame"] == a["frame"] + 1 for a, b in zip(recovery, recovery[1:])
            ),
            "continued_recovery_velocity_zero": bool(recovery)
            and all(r["velocity"][0] == 0 for r in recovery),
            "native_exit": bool(recovery)
            and contact_index + len(recovery) < len(rows)
            and rows[contact_index + len(recovery)]["state"]
            in (0, 1, 2, 3, 4, 5, 6, 24),
        }
    raise ValueError(case)


def light(rom, out, tag, save, profile, capture, meta, timing, cancel=False):
    boot = (Path(profile["captures"]) / "ram-03500.bin").read_bytes()
    actor = checked_offset(
        boot, k.p.sample(boot)["actor_address"], 0x38, "player actor"
    )
    initial = w.u32(boot, actor + 0x34)
    inputs = ([dict(start=4, end=10, buttons=["L"])] if initial != 1 else []) + [
        dict(start=35, end=40, buttons=["Right"]),
        dict(start=60, end=66, buttons=["A"]),
    ]
    state = meta["rundown"]["runtime"]["state"] - k.p.BASE
    rows, buttons, used, press = [], set(), set(), [-1]
    pcm, rate = [], []
    link_start = [-1]

    def hook(frame, lib):
        if frame < 0:
            return
        if capture and frame == 35:
            from tools.talon_pounce_lab import audio_capture

            rate[:] = audio_capture(lib, pcm)
        _, ram = k.ram_of(lib)
        checked_offset(ram, meta["rundown"]["runtime"]["state"], 64, "Rundown state")
        sample = k.p.sample(ram)
        st = list(struct.unpack_from("<16I", ram, state))
        buttons.clear()
        if st[5] and st[4] < 2 and st[4] not in used and frame > 66:
            used.add(st[4])
            press[0] = frame + 6
        if st[4] >= 1 and link_start[0] < 0:
            link_start[0] = frame
        if (
            cancel
            and link_start[0] >= 0
            and link_start[0] + 4 <= frame < link_start[0] + 10
        ):
            buttons.add("R")
        if frame < press[0] and (not cancel or link_start[0] < 0):
            buttons.add("A")
        actual_buttons = buttons | {
            b
            for item in inputs
            if item["start"] <= frame < item["end"]
            for b in item["buttons"]
        }
        rows.append(
            dict(
                frame=frame,
                form=w.u32(
                    ram,
                    checked_offset(ram, sample["actor_address"], 0x38, "player actor")
                    + 0x34,
                ),
                private=st,
                enemies=k.enemies(ram),
                buttons=sorted(actual_buttons),
                state=sample["controller"]["state_id_candidate"],
                position=sample["position_q12_candidate"],
                facing=sample["facing_candidate"],
            )
        )

    route, _ = k._run(
        rom,
        tag,
        inputs,
        frames=285 if capture else 235,
        bits=1 << 20,
        enemy_state=(-20, 70, 0),
        sparring=True,
        start_x=100 * 4096,
        place=(
            (10 * 4096, 246),
            (-80 * 4096, 246),
            (-85 * 4096, 246),
        ),
        save=save,
        caps=range(35, 271) if capture else (),
        extra_hook=timed_callback(hook, timing),
        live_buttons=buttons,
        core_options={
            b"melonds_jit_enable": b"enabled",
            b"melonds_jit_block_size": b"12",
        },
    )
    if capture:
        from tools.talon_pounce_lab import save_audio

        save_audio(out, pcm, rate[1])
        w.write_json(
            out / "capture.json",
            {
                "fps": rate[0],
                "audio_sample_rate": rate[1],
                "audio_start_frame": 35,
                "first_capture_frame": k.TRAINING_START + 35,
                "last_capture_frame": k.TRAINING_START + 270,
                "route": str(route),
            },
        )
    return rows, str(route)


def pier(rom, out, tag, save, meta, timing):
    from tools import midnight_rework_lab as lab

    patch = out / "entry.json"
    room, spawn, flag = 35, 3, 90
    words = (
        (0x020ED7AC, 1, 1, 0),
        (0x020ED7B4, 2, 0x46, room),
        (0x020ED7DC, 2, 2, 1),
        (0x020ED7E0, 3, 0, spawn),
    )
    w.write_json(
        patch,
        [
            dict(
                addr=a,
                expect=struct.pack("<I", 0xE3A00000 | r << 12 | old).hex(),
                hex=struct.pack("<I", 0xE3A00000 | r << 12 | new).hex(),
            )
            for a, r, old, new in words
        ],
    )
    state = meta["rundown"]["runtime"]["state"] - k.p.BASE
    rows = []
    buttons = set()
    hit = [-1]

    def hook(frame, lib):
        if frame < 0 and frame != -1300:
            return
        ptr, ram = k.ram_of(lib)
        stats = stats_offset(ram)
        flags = int.from_bytes(ram[stats + 0x1C : stats + 0x44], "little")
        if frame < 0:
            ct.memmove(
                ptr + stats + 0x1C, (flags & ~(1 << flag)).to_bytes(40, "little"), 40
            )
            return
        s = k.p.sample(ram)
        actor = checked_offset(ram, s["actor_address"], 0x38, "player actor")
        black = w.u32(ram, actor + 0x34) == 1
        x = s["position_q12_candidate"][0] / 4096
        buttons.clear()
        if not black:
            if frame % 60 < 6:
                buttons.add("L")
        elif not (flags >> flag & 1):
            buttons.add("Right")
            if x > -172 and frame % 70 < 8:
                buttons.add("A")
        if flags >> flag & 1 and hit[0] < 0:
            hit[0] = frame
        if hit[0] >= 0 and hit[0] + 4 <= frame < hit[0] + 10:
            buttons.add("A")
        rows.append(
            dict(
                private=list(
                    struct.unpack_from(
                        "<16I",
                        ram,
                        checked_offset(
                            ram,
                            meta["rundown"]["runtime"]["state"],
                            64,
                            "Rundown state",
                        ),
                    )
                ),
                frame=frame,
                room=w.u32(ram, stats),
                black=black,
                x=x,
                state=s["controller"]["state_id_candidate"],
                flag=bool(flags >> flag & 1),
                buttons=sorted(buttons),
            )
        )
        if hit[0] >= 0 and frame >= hit[0] + 80:
            return "stop"

    lab.JIT = True
    route, _ = lab.static_warp_runner(k._run)(
        rom,
        tag,
        [],
        frames=650,
        bits=0,
        patch=str(patch),
        sparring=True,
        save=save,
        caps=(),
        extra_hook=timed_callback(hook, timing),
        live_buttons=buttons,
    )
    return rows, str(route)


def heavy(rom, out, tag, save, profile_path, meta, timing, frames):
    from tools import (
        chapter_renewal_lab as q,
        creature_forge_lab as forge,
        midnight_rework_lab as lab,
        midnight_walk as mw,
    )

    os.environ["WOS_CHAPTER_LAB_SAVE"] = str(save)
    owned_player_lab.install(profile_path)
    q.configure_rooms(rom)
    forge.OUT = q.OUT = out
    q.RUN_TAG = ""
    forge.install(rom, 0)
    boss = meta["boarding"]["runtime"]["values"]["BOSS_CONFIG"]
    state = meta["rundown"]["runtime"]["state"] - k.p.BASE
    original = lab.Walker.tick
    rows = []
    attempt = [-200]
    press = [-1]

    def tick(self, frame, lib):
        if frame == -1100:
            ptr, ram = k.ram_of(lib)
            stats = stats_offset(ram)
            flags = int.from_bytes(ram[stats + 0x1C : stats + 0x44], "little") & ~(
                1 << 147
            )
            ct.memmove(ptr + stats + 0x1C, flags.to_bytes(40, "little"), 40)
        original(self, frame, lib)
        if frame < 0:
            return
        _, ram = k.ram_of(lib)
        s = k.p.sample(ram)
        hero = checked_offset(ram, s["actor_address"], 0x38, "player actor")
        pos = s["position_q12_candidate"]
        private = list(
            struct.unpack_from(
                "<16I",
                ram,
                checked_offset(
                    ram, meta["rundown"]["runtime"]["state"], 64, "Rundown state"
                ),
            )
        )
        foes = [
            e
            for e in k.enemies(ram)
            if w.u32(ram, checked_offset(ram, e["actor"], 0x44, "enemy actor") + 0x40)
            == boss
            and e["hp"] > 0
        ]
        self.buttons.clear()
        if w.u32(ram, hero + 0x34) != 1:
            if frame % 60 < 6:
                self.buttons.add("L")
        elif not foes:
            self.buttons.add("Right")
        else:
            enemy = foes[0]
            dx = enemy["position"][0] - pos[0]
            dy = enemy["position"][1] - pos[1]
            toward = "Right" if dx > 0 else "Left"
            st = s["controller"]["state_id_candidate"]
            if private[5] and private[4] < 2 and frame - attempt[0] > 10:
                attempt[0] = frame
                press[0] = frame + 6
            elif (
                st in (0, 1, 4, 5, 6, 24)
                and abs(dx) < 40 * 4096
                and abs(dy) < 15 * 4096
                and frame - attempt[0] > 100
            ):
                attempt[0] = frame
                press[0] = frame + 6
                self.buttons.add(toward)
            elif st in (0, 1, 4, 5, 6, 24):
                self.buttons.add(toward)
            if frame < press[0]:
                self.buttons.add("A")
        rows.append(
            dict(
                frame=frame,
                pos=pos,
                state=s["controller"]["state_id_candidate"],
                velocity=list(struct.unpack_from("<2i", ram, hero + 0x18)),
                buttons=sorted(self.buttons),
                private=private,
                enemies=foes,
            )
        )

    lab.Walker.tick = timed_callback(tick, timing)
    try:
        route = q.run(
            rom, tag, "ML_Venom", 2, [mw.wait(frames)], combat=True, heal=True
        )
    finally:
        lab.Walker.tick = original
    return rows, str(route["captures"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case", choices=("light", "heavy", "pier", "cancel"))
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--heavy-frames", type=int, default=900, help="boss room input frames"
    )
    p.add_argument(
        "--receiver-probe",
        action="store_true",
        help="build the verified private receiver observer",
    )
    p.add_argument(
        "--capture", action="store_true", help="capture light frames and mixed audio"
    )
    a = p.parse_args()
    started = time.perf_counter()
    rom = a.rom.resolve()
    out = a.out.resolve()
    if not out.is_relative_to((ROOT / "work").resolve()) or out.exists():
        p.error("--out must be a new directory under work/")
    if not 200 <= a.heavy_frames <= 2000:
        p.error("--heavy-frames must be between 200 and 2000")
    if a.capture and a.case != "light":
        p.error("--capture is supported for light only")
    meta = json.loads(rom.with_suffix(".build.json").read_text())
    if meta["output_rom_sha256"] != w.sha256(rom.read_bytes()):
        raise ValueError("ROM metadata does not match ROM")
    production_sha = w.sha256(rom.read_bytes())
    run_rom = rom
    probe_sha = None
    if (
        a.receiver_probe
        and production_sha
        != "ef2e0a0d74b1e4a32c8388ca9de0cfa852b68c6cf25efd23034aeab10e5dc458"
    ):
        raise ValueError("Observer is verified only for the retained fixed candidate")
    from tools import playtest

    actual_path = playtest.current_save().resolve()
    if out.is_relative_to((ROOT / "work/save-backups").resolve()) or out.is_relative_to(
        actual_path.parent
    ):
        p.error("--out must not be in save-backups or the actual battery directory")
    out.mkdir(parents=True)
    if a.receiver_probe:
        run_rom, probe_sha = make_receiver_probe(rom, out, meta)
    tag = "rd-" + uuid.uuid4().hex[:12]
    actual, before, save = v.copy_current(out)
    profile_path = owned_player_lab.measure(
        run_rom, out / "profile", capture_label=tag + "-profile"
    )
    profile = json.loads(profile_path.read_text())
    if w.sha256(before) != profile["source_sha256"]:
        raise ValueError("Battery changed while measuring profile")
    if not profile["ability_words"][0] & (1 << 20):
        raise ValueError("Current battery does not own Webbed Fury")
    old = k.rows_from
    k.rows_from = lambda path: (
        v.current_prefix(path) if str(path).endswith("oscorp-owned.json") else old(path)
    )
    timing = {"calls": 0, "seconds": 0.0}
    if a.case in ("light", "cancel"):
        rows, route = light(
            run_rom,
            out,
            tag,
            save,
            profile,
            a.capture,
            meta,
            timing,
            a.case == "cancel",
        )
    elif a.case == "pier":
        rows, route = pier(run_rom, out, tag, save, meta, timing)
    else:
        rows, route = heavy(
            run_rom, out, tag, save, profile_path, meta, timing, a.heavy_frames
        )
    checks = verdict(a.case, rows)
    setup = "exercised"
    if a.case == "heavy":
        damage = []
        for prev, row in zip(rows, rows[1:]):
            enemies = {enemy["actor"]: enemy for enemy in prev["enemies"]}
            for enemy in row["enemies"]:
                old = enemies.get(enemy["actor"])
                if old and 0 < enemy["hp"] < old["hp"]:
                    damage.append((row, enemy["actor"]))
        if not any(
            row["private"][4] >= 1
            and any(
                previous["frame"] < row["frame"] and prior_actor == actor
                for previous, prior_actor in damage
            )
            for row, actor in damage
        ):
            setup = "failed_to_exercise_linked_hit"
    checks["battery_and_copy_unchanged"] = (
        actual.read_bytes()
        == before
        == save.read_bytes()
        == Path(profile["source_save"]).read_bytes()
    )
    report = dict(
        case=a.case,
        setup=setup,
        passed=all(checks.values()),
        checks=checks,
        production_rom_sha256=w.sha256(rom.read_bytes()),
        fixture_rom_sha256=json.loads((Path(route) / "boot.json").read_text())[
            "rom_sha256"
        ],
        instrumented_rom_sha256=probe_sha,
        receiver_kind_samples=(
            [
                {
                    "frame": row["frame"],
                    "target": enemy["actor"],
                    "kind": row["private"][15],
                    "hp_before": before_enemies[enemy["actor"]]["hp"],
                    "hp_after": enemy["hp"],
                }
                for previous, row in zip(rows, rows[1:])
                for before_enemies in [
                    {enemy["actor"]: enemy for enemy in previous["enemies"]}
                ]
                for enemy in row["enemies"]
                if enemy["actor"] in before_enemies
                and 0 < enemy["hp"] < before_enemies[enemy["actor"]]["hp"]
            ]
            if probe_sha
            else None
        ),
        wall_seconds=round(time.perf_counter() - started, 3),
        callback_timing=timing,
        battery_sha256=w.sha256(before),
        route=route,
        rows=rows,
        limits="Fresh copied actual battery; disposable RAM/room fixtures; receiver kinds are sampled only with the opt-in observer and may be stale outside contact. Light uses placed enemies. Pier clears wall flag in RAM. Heavy heals player and clears defeated flag in RAM. No player feel or audio verdict.",
    )
    w.write_json(out / "result.json", report)
    print(json.dumps({"passed": report["passed"], "checks": checks, "route": route}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
