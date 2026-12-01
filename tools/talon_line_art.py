"""Private Talon Line ground phrases on the native 37-joint player rig.

Samples and contact indices are zero-based. Visual root motion is skeletal only;
actor movement, direction, collision, and hit reactions belong to the runtime.
"""

import struct
from tools.kit_choreography import Clip, author
from tools.gmb import Gmb
from tools.custom_formats import Gab
from tools.grip_compression import CompressedBlob, encode_backrefs

# A single Catmull-Rom timeline, rather than individually eased attack poses.
LINE = Clip(
    "talon_line",
    17,
    {
        "root": [
            (0, (0.0, 3.65, -0.15)),
            (4, (0.0, 3.48, 0.35)),
            (8, (0.0, 3.55, 0.48)),
            (13, (0.0, 3.42, 0.62)),
            (16, (0.0, 3.52, 0.38)),
        ],
        "pitch": [
            (0, 12.0),
            (3, 12.0),
            (6, 12.0),
            (8, 13.0),
            (11, 10.0),
            (13, 14.0),
            (16, 16.0),
        ],
        "yaw": [
            (0, -22.0),
            (3, 28.0),
            (6, 32.0),
            (8, -30.0),
            (11, -26.0),
            (13, 30.0),
            (16, 18.0),
        ],
        "spine_twist": [
            (0, -22.0),
            (3, 28.0),
            (6, 22.0),
            (8, -28.0),
            (11, -22.0),
            (13, 30.0),
            (16, 14.0),
        ],
        "spine_pitch": [
            (0, 5.0),
            (3, 14.0),
            (6, 4.0),
            (8, 15.0),
            (11, 4.0),
            (13, 16.0),
            (16, 8.0),
        ],
        "head_pitch": [(0, -6.0), (3, -16.0), (8, -14.0), (13, -18.0), (16, -8.0)],
        "hand_l": [
            (0, (2.0, 1.5, -1.0)),
            (2, (1.1, 1.1, 2.8)),
            (3, (0.55, 1.7, 4.0)),
            (5, (-0.6, -0.6, 0.7)),
            (8, (1.8, -0.6, -0.8)),
            (11, (2.0, 1.5, -1.0)),
            (13, (0.4, 1.25, 4.0)),
            (15, (-0.8, -1.25, 0.7)),
            (16, (0.3, -0.7, 0.6)),
        ],
        "hand_r": [
            (0, (-1.4, -0.3, 1.5)),
            (4, (-2.0, -0.6, -0.8)),
            (6, (-2.0, -1.2, -1.0)),
            (8, (-0.35, -1.1, 4.0)),
            (10, (0.5, 1.2, 0.8)),
            (13, (-1.7, -0.7, -0.8)),
            (16, (-1.8, 0.3, -1.0)),
        ],
        "elbow_l": [
            (0, (2.8, 0.2, -1.0)),
            (3, (2.0, -0.3, 1.3)),
            (7, (2.5, -0.7, -0.8)),
            (13, (2.0, -0.2, 1.4)),
            (16, (2.4, -0.5, 0.2)),
        ],
        "elbow_r": [
            (0, (-2.4, -0.5, 0.4)),
            (5, (-2.8, 0.2, -1.0)),
            (8, (-2.0, -0.3, 1.3)),
            (12, (-2.6, -0.5, -0.8)),
            (16, (-2.6, -0.3, -1.0)),
        ],
        "foot_l": [
            (0, (1.0, -3.1, 1.3)),
            (3, (1.0, -3.2, 1.6)),
            (6, (1.0, -2.6, 0.6)),
            (8, (1.0, -3.1, -1.0)),
            (11, (1.0, -2.7, 0.1)),
            (13, (1.0, -3.2, 1.6)),
            (16, (1.0, -3.1, 1.4)),
        ],
        "foot_r": [
            (0, (-1.0, -3.2, -1.4)),
            (3, (-1.0, -2.8, -0.5)),
            (6, (-1.0, -2.7, 1.0)),
            (8, (-1.0, -3.2, 1.5)),
            (11, (-1.0, -2.8, 0.2)),
            (13, (-1.0, -3.2, -1.2)),
            (16, (-1.0, -3.1, -1.2)),
        ],
    },
)


# Hook starts at the exact last pose of LINE. Native state47 retains facing,
# so the provisional rear claw reaches toward local negative Z.
# The left claw crosses the body,
# with shoulders, head and trailing arm settling at different times.
def hook(back=False):
    end = 13
    keys = {k: [(0, LINE.value(k, 16)), (end, LINE.value(k, 16))] for k in LINE.keys}
    keys.update(
        {
            "root": [
                (0, LINE.value("root", 16)),
                (4, (0.0, 3.3, -0.25) if back else (0.0, 3.3, 0.42)),
                (8, (0.0, 3.4, 0.05)),
                (13, (0.0, 3.6, -0.12)),
            ],
            "yaw": [
                (0, 18.0),
                (3, 40.0 if back else -16.0),
                (6, -46.0 if back else -50.0),
                (9, -32.0),
                (13, -14.0),
            ],
            "spine_twist": [
                (0, 14.0),
                (3, 0.0 if back else -10.0),
                (6, 0.0 if back else -38.0),
                (10, -22.0),
                (13, -8.0),
            ],
            "pitch": [(0, 16.0), (4, -20.0 if back else 25.0), (8, 12.0), (13, 7.0)],
            "spine_pitch": [(0, 8.0), (4, 0.0 if back else 18.0), (8, 8.0), (13, 2.0)],
            "head_pitch": [(0, -8.0), (5, -20.0), (10, -12.0), (13, -5.0)],
            "hand_l": [
                (0, LINE.value("hand_l", 16)),
                (2, (1.4, 1.0, -1.4)),
                (4, (0.5, 1.0, 3.9) if not back else (1.8, 0.5, -3.2)),
                (6, (-1.8, -0.3, 1.0) if not back else (-0.8, -0.6, -3.5)),
                (9, (-1.5, -1.0, -1.8) if not back else (-1.2, -0.8, -0.7)),
                (13, (0.8, -0.3, 0.8)),
            ],
            "hand_r": [
                (0, LINE.value("hand_r", 16)),
                (4, (-2.0, 0.4, -1.0)),
                (8, (-1.6, -0.7, 0.1)),
                (11, (-1.7, -0.4, 1.0)),
                (13, (-1.4, -0.2, 1.2)),
            ],
            "elbow_l": [
                (0, LINE.value("elbow_l", 16)),
                (4, (2.3, -0.2, 1.0)),
                (7, (1.5, -0.8, -0.5)),
                (11, (2.0, -0.5, -0.8)),
                (13, (2.2, -0.5, -0.3)),
            ],
            "elbow_r": [
                (0, LINE.value("elbow_r", 16)),
                (6, (-2.7, -0.4, -1.0)),
                (10, (-2.3, -0.5, 0.1)),
                (13, (-2.2, -0.5, 0.0)),
            ],
            "foot_l": [
                (0, LINE.value("foot_l", 16)),
                (5, (1.0, -3.2, 1.4)),
                (13, (1.0, -3.1, 1.2)),
            ],
            "foot_r": [
                (0, LINE.value("foot_r", 16)),
                (5, (-1.0, -3.2, -1.2)),
                (13, (-1.0, -3.1, -1.1)),
            ],
            "plant_l": [(0, 0.0), (3, 1.0), (13, 1.0)],
            "plant_r": [(0, 0.0), (3, 1.0), (13, 1.0)],
            "world_l": [(0, (1.0, 0.78, 1.5)), (13, (1.0, 0.78, 1.5))],
            "world_r": [(0, (-1.0, 0.78, -1.0)), (13, (-1.0, 0.78, -1.0))],
        }
    )
    return Clip("talon_back_hook" if back else "talon_hook", 14, keys)


HOOK, BACK = hook(), hook(True)
# Heavy ends after its second claw; a compact guard follows through without
# rearming the third strike. Target selection is a separate runtime problem.
HEAVY_GUARD = {
    "root": (0.0, 3.6, 0.0),
    "pitch": 8.0,
    "yaw": -8.0,
    "spine_twist": -5.0,
    "spine_pitch": 3.0,
    "head_pitch": -5.0,
    "hand_l": (1.2, 0.1, 1.1),
    "hand_r": (-1.2, 0.1, 1.1),
    "elbow_l": (2.2, -0.5, 0.0),
    "elbow_r": (-2.2, -0.5, 0.0),
    "foot_l": (1.0, -3.1, 1.2),
    "foot_r": (-1.0, -3.1, -1.1),
}
heavy_keys = {}
for channel in LINE.keys:
    values = []
    for frame in range(11):
        value = LINE.value(channel, frame)
        if channel.startswith("hand_"):
            value = (value[0] * 0.8, value[1] * 0.8, value[2] * 0.72)
        values.append((frame, value))
    values.append((13, HEAVY_GUARD[channel]))
    heavy_keys[channel] = values
HEAVY = Clip("talon_heavy_double", 14, heavy_keys)
PARTS = ("Line", "Hook", "Back", "Heavy")
CLIPS = (LINE, HOOK, BACK, HEAVY)
# Ground windows span two samples so normal rates below 2 cannot skip a strike.
CONTACTS = ((3, 4, 8, 9, 13, 14), (4, 5), (4, 5), (3, 4, 8, 9))
STRIKES = ((3, 8, 13), (4,), (4,), (3, 8))
TEMPLATES = (
    "spd_GroundAttack12.sca",
    "spd_BreakingOutOfGrapple.sca",
    "spd_Fall.sca",
    "spd_PowerLauncherAttack.sca",
)
NAMES = tuple(f"zz_TL_{part}.{ext}" for part in PARTS for ext in ("sca", "gmb", "gab"))


def resources(names, blobs, parents, parts=PARTS):
    """Create new SCA/GMB/GAB triples; preserve all existing resource bytes."""
    if len(names) != len(blobs) or len(set(names)) != len(names):
        raise ValueError("Resource names must uniquely match the blobs")
    if len(set(parts)) != len(parts) or any(part not in PARTS for part in parts):
        raise ValueError("Unknown or duplicate Talon Line part")
    if any(
        f"zz_TL_{part}.{ext}" in names
        for part in parts
        for ext in ("sca", "gmb", "gab")
    ):
        raise ValueError("Talon Line private resource name already exists")
    idle = blobs[names.index("spd_Idle.sca")]
    extras = {}
    for part, clip, contacts, strikes, template in zip(
        PARTS, CLIPS, CONTACTS, STRIKES, TEMPLATES
    ):
        if part not in parts:
            continue
        stem = "zz_TL_" + part
        carrier = "spd_BackAttack.gmb" if part == "Back" else "spd_GroundAttack12.gmb"
        g = Gmb.parse(CompressedBlob.parse(blobs[names.index(carrier)]).decoded)
        sca, _ = author(blobs[names.index(template)], idle, parents, clip)
        raw = struct.pack(
            "<4H", g.unknown_u16_00, clip.samples, len(g.channels), g.unknown_u16_06
        )
        for c in g.channels:
            raw += struct.pack("<hH", c.kind, c.unknown_u16_02)
            attack = c.kind == 3 and {c.words(f)[5] for f in range(g.record_count)} == {
                0,
                1,
            }
            if attack:
                on = next(
                    r for r in c.records if struct.unpack_from("<i", r, 20)[0] == 1
                )
                off = next(
                    r for r in c.records if struct.unpack_from("<i", r, 20)[0] == 0
                )
                raw += b"".join(
                    on if f in contacts else off for f in range(clip.samples)
                )
            else:
                raw += b"".join(
                    c.records[min(f, g.record_count - 1)] for f in range(clip.samples)
                )
        if Gmb.parse(raw).to_bytes() != raw:
            raise ValueError(f"{stem}: GMB round trip failed")
        # Native event 1/5 appears in ground attacks; its exact meaning is not
        # established, so mixed-audio playback still requires review.
        events = sorted(
            [(max(0, a - 2), 1, 5) for a in strikes]
            + [(a + 3, 7, 0) for a in strikes[:-1]]
        )
        gab = b"".join(struct.pack("<3H", *event) for event in events) + b"\xff" * 6
        gab += bytes(-len(gab) % 4)
        if Gab.parse(gab).to_bytes() != gab:
            raise ValueError(f"{stem}: GAB round trip failed")
        extras.update(
            {
                stem + ".sca": sca,
                stem + ".gmb": encode_backrefs(raw),
                stem + ".gab": gab,
            }
        )
    return extras
