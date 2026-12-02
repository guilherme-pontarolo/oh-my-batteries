"""The pop-up and tray menu use the sounds at the right moments (no window or tray icon is created)."""
import os
import queue
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from oh_my_batteries import app, popup
except (ImportError, AttributeError, OSError, ValueError):  # needs Windows + dependencies
    app = popup = None

from oh_my_batteries import config  # noqa: E402
from oh_my_batteries.alerts import Alert  # noqa: E402


def make_cfg(**sound):
    return {"popup": dict(config.DEFAULTS["popup"]), "sound": {**config.DEFAULTS["sound"], **sound}}


@unittest.skipIf(popup is None, "needs Windows and the app dependencies")
class PopupSound(unittest.TestCase):
    def setUp(self):
        self.pm = popup.PopupManager.__new__(popup.PopupManager)
        self.pm.root = mock.Mock()
        self.pm.cfg = make_cfg()
        self.pm.q = queue.Queue()
        self.pm.pending = {}
        self.pm.items_for = lambda ids: [{"id": i, "name": i} for i in (ids or ["a"])]
        self.pm._show = mock.Mock()
        patcher = mock.patch.object(popup.sound, "play")
        self.play = patcher.start()
        self.addCleanup(patcher.stop)

    def tick(self, fullscreen=False):
        with mock.patch.object(popup.system, "is_fullscreen", return_value=fullscreen):
            self.pm._tick()

    def test_held_alert_sounds_only_when_shown(self):
        self.pm.alert("a", Alert(30, "x"))
        self.tick(fullscreen=True)
        self.play.assert_not_called()
        self.tick()
        self.play.assert_called_once_with("low", self.pm.cfg)
        self.tick()
        self.play.assert_called_once()

    def test_simultaneous_alerts_play_one_sound_by_priority(self):
        self.pm.alert("a", Alert(100, "full", charged=True))
        self.pm.alert("b", Alert(5, "x", critical=True))
        self.tick()
        self.play.assert_called_once_with("critical", self.pm.cfg)

    def test_an_error_does_not_stop_later_popups(self):
        self.pm._show.side_effect = [RuntimeError("boom"), None, RuntimeError("boom")]
        self.pm.summary("first")
        self.pm.summary("second")
        self.pm.alert("a", Alert(30, "x"))
        with mock.patch("traceback.print_exc") as log:
            self.tick()
        self.assertEqual(self.pm._show.call_count, 3)
        self.assertEqual(log.call_count, 2)
        self.play.assert_called_once_with("low", self.pm.cfg)  # still heard, even if it can't be drawn
        self.pm.root.after.assert_called_once_with(250, self.pm._tick)

    def test_a_failing_fullscreen_check_keeps_the_loop_alive(self):
        self.pm.alert("a", Alert(30, "x"))
        with mock.patch.object(popup.system, "is_fullscreen", side_effect=RuntimeError("boom")), \
             mock.patch("traceback.print_exc"):
            self.pm._tick()
        self.pm.root.after.assert_called_once_with(250, self.pm._tick)
        self.tick()
        self.play.assert_called_once()

    def test_summary_is_silent(self):
        self.pm.summary("hi")
        self.tick()
        self.pm._show.assert_called_once()
        self.play.assert_not_called()


@unittest.skipIf(app is None, "needs Windows and the app dependencies")
class TraySound(unittest.TestCase):
    def setUp(self):
        self.app = app.App.__new__(app.App)
        self.app.cfg = make_cfg()
        self.app.cfg["popup"]["corner"] = "bottom-right"
        self.app.cfg_mtime = 1
        self.app.runtimes = [mock.Mock()]
        self.app.popup = mock.Mock()

    def item(self, key):
        return next(i for i in self.app._menu(mock.Mock()).items if i.text == app.t(key))

    def test_toggle_saves_and_does_not_trigger_restart(self):
        with mock.patch.object(app.config, "save_sound_enabled") as save, \
             mock.patch.object(app.config, "mtime", return_value=2):
            self.assertTrue(self.item("menu.sound").checked)
            self.item("menu.sound")(None)
        save.assert_called_once_with(False)
        self.assertFalse(self.item("menu.sound").checked)
        self.assertEqual(self.app.cfg_mtime, 2)
        self.app.runtimes[0].icon.update_menu.assert_called_once()

    def test_test_alert_plays_low_sound(self):
        with mock.patch.object(app.sound, "play") as play:
            self.item("menu.test")(None)
        play.assert_called_once_with("low", self.app.cfg)
        self.app.popup.summary.assert_called_once()


if __name__ == "__main__":
    unittest.main()
