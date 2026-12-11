import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import state  # noqa: E402
from oh_my_batteries.state import Tracker  # noqa: E402


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now


def feed(tracker, clock, readings):
    """readings: (minutes since the previous reading, pct, charging)."""
    for minutes, pct, charging in readings:
        clock.now += minutes * 60
        tracker.update(pct, charging)


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        patcher = mock.patch.object(state.time, "time", self.clock)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_learns_steady_discharge(self):
        t = Tracker({})
        feed(t, self.clock, [(0, 60, False), (30, 59, False), (10, 58, False), (10, 57, False)])
        self.assertAlmostEqual(t.s["discharge_min_per_pct"], 10, places=1)

    def test_jitter_between_two_steps_is_not_discharge(self):
        # real MCHOSE V9 Pro log: 60 -> 50 after ~3 h, then flips 50 <-> 60 every few minutes
        t = Tracker({}, step=10)
        feed(t, self.clock, [(0, 60, False), (10, 50, False)])  # first drop: start of 50 unknown
        for _ in range(20):
            feed(t, self.clock, [(1.5, 60, False), (8, 50, False)])
        self.assertIsNone(t.s["discharge_min_per_pct"])
        feed(t, self.clock, [(200, 40, False)])  # the real next drop, 10 steps of 1%
        rate = t.s["discharge_min_per_pct"]
        self.assertGreater(rate, 30)  # (10 + 20*9.5 + 200) / 10 = 40 min per %
        feed(t, self.clock, [(1.5, 50, False)])  # flips back up: estimate still counts from 40%
        self.assertGreater(t.estimate_minutes(), 40 * 30 - 5)

    def test_big_rise_without_charging_flag_starts_over(self):
        t = Tracker({}, step=10)
        feed(t, self.clock, [(0, 50, False), (60, 40, False), (60, 30, False)])
        before = t.s["discharge_min_per_pct"]
        feed(t, self.clock, [(120, 100, False), (5, 90, False)])  # charged unseen; 5 min is not a rate
        self.assertEqual(t.s["discharge_min_per_pct"], before)

    def test_charging_learns_on_new_highs_only(self):
        t = Tracker({}, step=10)
        feed(t, self.clock, [(0, 20, True), (5, 30, True), (20, 40, True), (1, 30, True), (19, 50, True)])
        self.assertAlmostEqual(t.s["charge_min_per_pct"], 2, places=1)

    def test_drops_rates_learned_by_the_old_method(self):
        t = Tracker({"discharge_min_per_pct": 1.07, "charge_min_per_pct": 2.0})
        self.assertIsNone(t.s["discharge_min_per_pct"])
        self.assertIsNone(t.s["charge_min_per_pct"])
        t.s["discharge_min_per_pct"] = 9.0
        self.assertEqual(Tracker(t.s).s["discharge_min_per_pct"], 9.0)


if __name__ == "__main__":
    unittest.main()
