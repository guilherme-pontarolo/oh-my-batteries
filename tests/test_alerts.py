import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries.alerts import Alert, AlertState, effective_levels, sound_kind  # noqa: E402

CFG = [
    {"level": 50, "text": "metade"},
    {"level": 30, "text": "conveniente"},
    {"level": 15, "text": "hoje"},
    {"level": 5, "text": "agora", "critical": True},
]


def make(step=1):
    return AlertState(effective_levels(CFG, step), "cheio", {}, step)


class EffectiveLevels(unittest.TestCase):
    def test_step_1_keeps_levels(self):
        self.assertEqual([a.level for a in effective_levels(CFG, 1)], [50, 30, 15, 5])

    def test_step_10_rounds_up(self):
        levels = effective_levels(CFG, 10)
        self.assertEqual([a.level for a in levels], [50, 30, 20, 10])
        self.assertTrue(levels[-1].critical)

    def test_collision_keeps_most_critical(self):
        cfg = [{"level": 12, "text": "a"}, {"level": 18, "text": "b"}]
        (only,) = effective_levels(cfg, 10)
        self.assertEqual((only.level, only.text), (20, "a"))


    def test_default_text_by_tier(self):
        cfg = [{"level": 5}, {"level": 50}, {"level": 30}]
        texts = [a.text for a in effective_levels(cfg, 1, default_text=lambda tier: f"t{tier}")]
        self.assertEqual(texts, ["t0", "t1", "t2"])


class Discharge(unittest.TestCase):
    def test_no_alert_above_levels(self):
        s = make()
        self.assertIsNone(s.check(80, False))

    def test_each_level_fires_once(self):
        s = make()
        self.assertEqual(s.check(50, False).text, "metade")
        self.assertIsNone(s.check(49, False))
        self.assertIsNone(s.check(45, False))
        self.assertEqual(s.check(30, False).text, "conveniente")
        self.assertEqual(s.check(15, False).text, "hoje")
        a = s.check(5, False)
        self.assertEqual(a.text, "agora")
        self.assertTrue(a.critical)
        self.assertIsNone(s.check(3, False))

    def test_jump_shows_only_lowest_and_marks_all(self):
        s = make()
        self.assertEqual(s.check(12, False).text, "hoje")
        self.assertIsNone(s.check(11, False))
        self.assertEqual(s.check(5, False).text, "agora")

    def test_small_bounce_does_not_refire(self):
        s = make()
        s.check(30, False)
        self.assertIsNone(s.check(31, False))
        self.assertIsNone(s.check(30, False))

    def test_recharge_rearms_levels(self):
        s = make()
        s.check(30, False)
        s.check(80, True)
        self.assertEqual(s.check(50, False).text, "metade")

    def test_no_discharge_alert_while_charging(self):
        s = make()
        self.assertIsNone(s.check(40, True))

    def test_state_survives_restart(self):
        store = {}
        AlertState(effective_levels(CFG, 1), "cheio", store).check(30, False)
        again = AlertState(effective_levels(CFG, 1), "cheio", store)
        self.assertIsNone(again.check(30, False))

    def test_mouse_steps(self):
        s = make(step=10)
        self.assertEqual(s.check(50, False).text, "metade")
        self.assertEqual(s.check(40, False), None)
        self.assertEqual(s.check(20, False).text, "hoje")
        self.assertEqual(s.check(10, False).text, "agora")

    def test_one_step_jitter_does_not_refire(self):
        # MCHOSE V9 Pro: reports in 10% steps and flips 60<->50 for hours near the boundary
        s = make(step=10)
        self.assertEqual(s.check(50, False).text, "metade")
        for pct in (60, 50, 60, 50, 40, 50, 40, 30):
            a = s.check(pct, False)
            if pct == 30:
                self.assertEqual(a.text, "conveniente")
            else:
                self.assertIsNone(a, pct)
        for pct in (40, 30, 40, 30):
            self.assertIsNone(s.check(pct, False), pct)

    def test_real_recovery_rearms_step_device(self):
        s = make(step=10)
        s.check(50, False)
        s.check(70, False)  # charged where the app can't see it (wall adapter)
        self.assertEqual(s.check(50, False).text, "metade")


class FullCharge(unittest.TestCase):
    def test_full_once_per_charge(self):
        s = make()
        self.assertIsNone(s.check(90, True))
        self.assertEqual(s.check(100, True).text, "cheio")
        self.assertIsNone(s.check(100, True))
        s.check(100, False)
        self.assertEqual(s.check(100, True).text, "cheio")

    def test_full_disabled_with_empty_text(self):
        s = AlertState(effective_levels(CFG, 1), "", {})
        self.assertIsNone(s.check(100, True))


class SoundKindTest(unittest.TestCase):
    def test_full_alert_is_charged(self):
        a = make().check(100, True)
        self.assertTrue(a.charged)
        self.assertFalse(a.critical)

    def test_sound_kind_priority(self):
        full = Alert(100, "", charged=True)
        self.assertEqual(sound_kind([full, Alert(30, "")]), "low")
        self.assertEqual(sound_kind([Alert(30, ""), Alert(5, "", critical=True)]), "critical")
        self.assertEqual(sound_kind([full]), "charged")
        self.assertIsNone(sound_kind([]))


if __name__ == "__main__":
    unittest.main()
