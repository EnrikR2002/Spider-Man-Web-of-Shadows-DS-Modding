"""Scope and deterministic packaging of the private scoped-drag candidate."""

import struct
import unittest
from pathlib import Path

from tools import spider2099, talon_line as build, tasm_kit as kit, wos_tool as w
from tools.qol_suits_menu import decode_grown


class OptionalRoutes(unittest.TestCase):
    def test_appending_optional_routes_preserves_existing_triplet_indices(self):
        parts = ("Line", "Hook", "Back", "Heavy")
        names = ["unrelated"] + [
            f"zz_TL_{part}.{ext}" for part in parts for ext in ("sca", "gmb", "gab")
        ]
        front = build.route_records(names, ("Line", "Hook"))
        optional = build.route_records(names, parts)
        self.assertEqual(front, optional[: len(front)])
        self.assertEqual(struct.unpack("<12I", optional), tuple(range(1, 13)))
        with self.assertRaises(ValueError):
            build.route_records(names, ("Back", "Back"))
        with self.assertRaises(ValueError):
            build.route_records(names, ("Unknown",))


@unittest.skipUnless(build.PARENT_PATH.exists(), "private v0.44.0 parent missing")
class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = build.PARENT_PATH.read_bytes()
        cls.result, cls.report = build.apply_rom(cls.parent)

    def test_private_triples_and_narrow_string_changes(self):
        names, blobs = spider2099.resources(self.parent)
        out_names, out_blobs = spider2099.resources(self.result)
        expected = [
            f"zz_TL_{part}.{ext}"
            for part in build.PARTS
            for ext in ("sca", "gmb", "gab")
        ]
        self.assertEqual(out_names[: len(names)], names)
        self.assertEqual(out_names[len(names) :], expected)
        self.assertEqual(
            {name for name, a, b in zip(names, blobs, out_blobs) if a != b},
            {"American.strings", "English.strings", "GlobFiles.txt"},
        )
        for name in ("American.strings", "English.strings"):
            data = out_blobs[out_names.index(name)]
            for slot, value in build.TEXT.items():
                self.assertEqual(decode_grown(data, slot), value)
        self.assertEqual(self.report["added_resources"], expected)
        self.assertTrue(self.report["research_only"])

    def test_routes_and_scoped_contact_hook(self):
        h = w.parse_header(self.result)
        arm = self.result[h["arm9_offset"] : h["arm9_offset"] + h["arm9_size"]]
        names, _ = spider2099.resources(self.result)
        rt = self.report["runtime"]
        off = kit.SOURCE + rt["routes"] - kit.TARGET
        actual = struct.unpack_from(f"<{3*len(build.PARTS)}I", arm, off)
        expected = tuple(
            names.index(f"zz_TL_{p}.{e}")
            for p in build.PARTS
            for e in ("sca", "gmb", "gab")
        )
        self.assertEqual(actual, expected)
        self.assertEqual(len(rt["hooks"]), len(build.HOOKS))
        self.assertEqual(rt["values"]["HOOK_KIND"], 0x1C)
        self.assertEqual(rt["values"]["OLD_UPDATE"], 0x0217AA6C)
        self.assertEqual(
            [h["site"] for h in rt["hooks"]], [item[0] for item in build.HOOKS]
        )
        state_offset = kit.SOURCE + rt["state"] - kit.TARGET
        self.assertEqual(
            arm[state_offset : state_offset + build.STATE_BYTES],
            bytes(build.STATE_BYTES),
        )
        before_header = w.parse_header(self.parent)
        before = self.parent[
            before_header["arm9_offset"] : before_header["arm9_offset"]
            + before_header["arm9_size"]
        ]
        self.assertNotEqual(
            w.u32(arm, 0x02078628 - kit.BASE), w.u32(before, 0x02078628 - kit.BASE)
        )

    def test_rejects_unpinned_parent_and_existing_output(self):
        with self.assertRaises(ValueError):
            build.apply_rom(bytes(512))
        with self.assertRaises(ValueError):
            build.generate(Path("build/version-0.44.0-final"))


if __name__ == "__main__":
    unittest.main()
