import unittest
from tools.rundown_lab import verdict


class VerdictTests(unittest.TestCase):
    def test_empty_does_not_pass(self):
        for case in ("light", "heavy", "pier"):
            self.assertFalse(all(verdict(case, []).values()))

    def test_heavy_requires_real_damage_and_complete_stop(self):
        idle = [0] * 16
        idle[3] = 1
        hit = idle.copy()
        hit[3] = 1
        hit[4] = 1
        hit[5] = 2
        hit[14] = 1

        def row(frame, hp, state, private, vx=0):
            return dict(
                frame=frame,
                private=private,
                state=state,
                velocity=[vx, 0],
                enemies=[dict(actor=1, hp=hp)],
            )

        rows = [
            row(1, 100, 2, idle),
            row(2, 90, 44, idle),
            row(3, 80, 44, hit),
            row(4, 80, 44, hit),
            row(5, 80, 44, hit),
            row(6, 80, 44, hit),
            row(7, 80, 44, hit),
            row(8, 80, 0, idle),
        ]
        self.assertTrue(all(verdict("heavy", rows).values()))
        rows[3]["velocity"][0] = 1
        self.assertFalse(verdict("heavy", rows)["continued_recovery_velocity_zero"])
        rows[3]["velocity"][0] = 0
        rows[1]["enemies"][0]["hp"] = 100
        self.assertFalse(verdict("heavy", rows)["same_boss_two_hp_drops"])
        rows[3]["private"] = hit.copy()
        rows[3]["private"][4] = 1
        rows[3]["enemies"][0]["hp"] = 70
        self.assertFalse(verdict("heavy", rows)["no_extra_damage_during_recovery"])

    def test_pier_requires_callback_and_post_callback_a(self):
        rows = [
            dict(
                room=35, black=True, flag=False, state=2, private=[0] * 16, buttons=[]
            ),
            dict(
                room=35, black=True, flag=True, state=44, private=[0] * 16, buttons=[]
            ),
            dict(
                room=35, black=True, flag=True, state=0, private=[0] * 16, buttons=["A"]
            ),
        ]
        self.assertTrue(all(verdict("pier", rows).values()))
        rows[-1]["buttons"] = []
        self.assertFalse(verdict("pier", rows)["post_callback_a"])
        rows[-1]["private"][5] = 1
        self.assertFalse(verdict("pier", rows)["prop_only_no_chain"])

    def test_light_damage_must_be_same_target_and_new_knockdown(self):
        rows = []
        for frame, hp, link, state in (
            (0, 100, 0, 0),
            (1, 100, 0, 0),
            (2, 90, 0, 41),
            (3, 90, 0, 41),
            (4, 80, 1, 41),
            (5, 80, 1, 41),
            (6, 70, 2, 41),
            (7, 70, 2, 48),
        ):
            private = [0] * 16
            private[3] = 1
            private[4] = link
            rows.append(
                dict(
                    frame=frame,
                    private=private,
                    buttons=["A"] if frame in (1, 3, 5) else [],
                    enemies=[dict(actor=1, hp=hp, state=state)],
                )
            )
        self.assertTrue(all(verdict("light", rows).values()))
        rows[4]["enemies"][0]["actor"] = 2
        self.assertFalse(verdict("light", rows)["aligned_same_target_contacts"])

    def test_pointer_bounds_and_alignment(self):
        from tools.rundown_lab import checked_offset
        from tools.kit_lab import p

        ram = bytes(256)
        self.assertEqual(checked_offset(ram, p.BASE + 4, 4, "test"), 4)
        for address in (p.BASE + 1, p.BASE - 4, p.BASE + 256):
            with self.assertRaises(ValueError):
                checked_offset(ram, address, 4, "test")


if __name__ == "__main__":
    unittest.main()
