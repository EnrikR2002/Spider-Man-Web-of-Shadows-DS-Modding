"""Private Talon Line native rig and contact-carrier invariants."""

import unittest
from pathlib import Path
from tools import spider2099, talon_line_art as art
from tools.animation_rig import AnimationRig
from tools.kit_choreography import Rig
from tools.custom_formats import Gab
from tools.grip_compression import CompressedBlob
from tools.gmb import Gmb
from tools.sca import Sca
from tools.sca_author import sample

ROM = Path("build/version-0.44.0-final/Versioned.nds")


class Phrase(unittest.TestCase):
    def test_hook_seams_and_two_frame_contacts(self):
        for clip in (art.HOOK, art.BACK):
            for channel in art.LINE.CHANNELS:
                self.assertEqual(
                    art.LINE.value(channel, 16), clip.value(channel, 0), channel
                )
        for strikes, contacts in zip(art.STRIKES, art.CONTACTS):
            self.assertEqual(
                contacts, tuple(f for strike in strikes for f in (strike, strike + 1))
            )
            self.assertTrue(all(b - a >= 5 for a, b in zip(strikes, strikes[1:])))


@unittest.skipUnless(ROM.exists(), "private v0.44.0 recipe missing")
class NativeBake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names, cls.blobs = spider2099.resources(ROM.read_bytes())
        cls.before = tuple(cls.blobs)
        cls.parents = AnimationRig.parse(
            cls.blobs[cls.names.index("spd.nsbmd")]
        ).parents
        cls.assets = art.resources(cls.names, cls.blobs, cls.parents)

    def test_native_layout_and_preserved_scale(self):
        self.assertEqual(tuple(self.blobs), self.before)
        for part, clip, template in zip(art.PARTS, art.CLIPS, art.TEMPLATES):
            raw = self.assets[f"zz_TL_{part}.sca"]
            result = Sca.parse(raw)
            original = Sca.parse(self.blobs[self.names.index(template)])
            self.assertEqual(
                (result.frame_count, result.joint_count), (clip.samples, 37)
            )
            self.assertEqual(result.to_bytes(), raw)
            for j in range(37):
                for f in range(clip.samples):
                    self.assertEqual(
                        sample(original, j, f, "scale"), sample(result, j, f, "scale")
                    )
        line = Sca.parse(self.assets["zz_TL_Line.sca"])
        for part in ("Hook", "Back"):
            hook = Sca.parse(self.assets[f"zz_TL_{part}.sca"])
            for j in range(37):
                for channel in ("translation", "rotation", "scale"):
                    self.assertEqual(
                        sample(line, j, 16, channel), sample(hook, j, 0, channel)
                    )

    def test_authored_claw_levels_and_hook_follow_through(self):
        rig = Rig(Sca.parse(self.blobs[self.names.index("spd_Idle.sca")]), self.parents)
        points = []
        for clip, frame, joint in (
            (art.LINE, 3, 9),
            (art.LINE, 8, 19),
            (art.LINE, 13, 9),
            (art.HOOK, 4, 9),
            (art.HOOK, 9, 9),
        ):
            _, positions = rig.pose(clip, frame).fk()
            points.append(positions[joint])
        self.assertGreater(points[0][1], points[1][1] + 0.5)
        self.assertGreater(points[2][1], points[1][1] + 0.3)
        self.assertGreater(points[3][2], points[4][2] + 3.0)

    def test_contact_carrier_and_events(self):
        for part, clip, contacts, strikes in zip(
            art.PARTS, art.CLIPS, art.CONTACTS, art.STRIKES
        ):
            carrier = (
                "spd_BackAttack.gmb" if part == "Back" else "spd_GroundAttack12.gmb"
            )
            base = Gmb.parse(
                CompressedBlob.parse(self.blobs[self.names.index(carrier)]).decoded
            )
            g = Gmb.parse(
                CompressedBlob.parse(self.assets[f"zz_TL_{part}.gmb"]).decoded
            )
            self.assertEqual(g.record_count, clip.samples)
            self.assertEqual(
                [(c.kind, c.unknown_u16_02) for c in g.channels],
                [(c.kind, c.unknown_u16_02) for c in base.channels],
            )
            attack = g.channels[2]
            self.assertEqual(
                tuple(f for f in range(g.record_count) if attack.words(f)[5]), contacts
            )
            source = base.channels[2]
            native = {r for r in source.records}
            self.assertTrue(all(r in native for r in attack.records))
            events = Gab.parse(self.assets[f"zz_TL_{part}.gab"]).records
            self.assertEqual(
                tuple(e[0] for e in events if e[1] == 7),
                tuple(f + 3 for f in strikes[:-1]),
            )
            self.assertEqual(
                tuple(e[0] for e in events if e[1:] == (1, 5)),
                tuple(f - 2 for f in strikes),
            )

    def test_rear_uses_native_back_extent_and_heavy_settles_after_two_hits(self):
        back = Gmb.parse(CompressedBlob.parse(self.assets["zz_TL_Back.gmb"]).decoded)
        front = Gmb.parse(CompressedBlob.parse(self.assets["zz_TL_Hook.gmb"]).decoded)
        native = Gmb.parse(
            CompressedBlob.parse(
                self.blobs[self.names.index("spd_BackAttack.gmb")]
            ).decoded
        )
        self.assertEqual(back.channels[2].records[4], native.channels[2].records[5])
        self.assertEqual(back.channels[2].words(4)[2], -18760)
        self.assertEqual(front.channels[2].words(4)[2], 18386)
        for channel, value in art.HEAVY_GUARD.items():
            self.assertEqual(art.HEAVY.value(channel, 13), value)
        self.assertEqual(art.STRIKES[3], (3, 8))

    def test_selection_and_duplicate_guard(self):
        selected = art.resources(
            self.names, self.blobs, self.parents, parts=("Line", "Hook")
        )
        self.assertEqual(
            set(selected),
            {f"zz_TL_{p}.{e}" for p in ("Line", "Hook") for e in ("sca", "gmb", "gab")},
        )
        self.assertEqual(selected, {k: self.assets[k] for k in selected})
        with self.assertRaises(ValueError):
            art.resources(self.names, self.blobs, self.parents, parts=("Line", "Line"))
        with self.assertRaises(ValueError):
            art.resources(
                self.names + ["zz_TL_Line.sca"],
                self.blobs + [b""],
                self.parents,
                parts=("Line",),
            )


if __name__ == "__main__":
    unittest.main()
