"""Where the tray shows no tooltip (Ubuntu's AppIndicator), the battery text is the first line of the menu."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from oh_my_batteries import app
except Exception:  # hidapi/pystray missing, or no display for pystray
    app = None


@unittest.skipIf(app is None, "needs hidapi, pystray and a display")
class TrayStatus(unittest.TestCase):
    def setUp(self):
        self.app = app.App.__new__(app.App)
        self.app.cfg = {"popup": {"corner": "top-right"}, "sound": {"enabled": True}}
        self.rt = app.Runtime.__new__(app.Runtime)
        self.rt.icon = mock.Mock(title="Mouse: 90%")

    def tooltip(self, value):
        return mock.patch.object(app.system, "TRAY_TOOLTIP", value)

    def test_without_tooltip_the_first_item_is_the_live_text(self):
        with self.tooltip(False):
            first = self.app._menu(self.rt).items[0]
        self.assertEqual(first.text, "Mouse: 90%")
        self.assertFalse(first.enabled)
        self.rt.icon.title = "Mouse: 80%"
        self.assertEqual(first.text, "Mouse: 80%")

    def test_with_tooltip_the_menu_is_unchanged(self):
        with self.tooltip(True):
            items = self.app._menu(self.rt).items
        self.assertEqual(items[0].text, app.t("menu.show"))

    def test_new_text_refreshes_the_menu_only_without_tooltip(self):
        for tooltip, calls in ((False, 1), (True, 0)):
            with self.subTest(tooltip=tooltip), self.tooltip(tooltip):
                self.rt.icon = mock.Mock(title="old")
                self.rt._set_title("new")
                self.rt._set_title("new")  # same text: an open menu is not rebuilt
                self.assertEqual(self.rt.icon.title, "new")
                self.assertEqual(self.rt.icon.update_menu.call_count, calls)

    def test_a_broken_tray_icon_does_not_stop_the_alert(self):
        alert = object()
        self.rt.dev = SimpleNamespace(id="m", name="Mouse", glyph="mouse")
        self.rt.app = SimpleNamespace(popup=mock.Mock())
        self.rt.tracker = mock.Mock(estimate_minutes=mock.Mock(return_value=None))
        self.rt.alerts = mock.Mock(check=mock.Mock(return_value=alert))
        type(self.rt.icon).icon = mock.PropertyMock(side_effect=RuntimeError("tray gone"))
        with self.tooltip(False), mock.patch.object(app.state, "save"), mock.patch("traceback.print_exc") as log:
            self.rt.on_reading(SimpleNamespace(pct=15, charging=False))
        self.rt.app.popup.alert.assert_called_once_with("m", alert)
        log.assert_called_once()

    def test_loop_errors_reach_the_menu(self):
        stop = SimpleNamespace(is_set=mock.Mock(side_effect=[False, True]))
        self.rt.app = SimpleNamespace(stop=stop, wake=mock.Mock(), cfg={"poll_interval": 1})
        self.rt.dev = SimpleNamespace(name="Mouse", read=mock.Mock(side_effect=RuntimeError("boom")))
        with self.tooltip(False):
            self.rt.poll_loop()
        self.assertIn("boom", self.rt.icon.title)
        self.rt.icon.update_menu.assert_called_once()


if __name__ == "__main__":
    unittest.main()
