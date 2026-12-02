"""Linux backend (oh_my_batteries/system/linux.py)."""
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries.system import linux  # noqa: E402


def fake_x(outputs):
    """Patches linux._run: maps the command (tuple) to its stdout; anything else fails (returns None)."""
    return mock.patch.object(linux, "_run", side_effect=lambda args: outputs.get(tuple(args)))


ACTIVE = ("xprop", "-root", "_NET_ACTIVE_WINDOW")
STATE = ("xprop", "-id", "0x3a00007", "_NET_WM_STATE")
WORKAREA = ("xprop", "-root", "_NET_WORKAREA")
MONITORS = ("xrandr", "--listmonitors")


class Fullscreen(unittest.TestCase):
    def test_fullscreen_true_when_active_window_state_has_fullscreen(self):
        with fake_x({ACTIVE: "_NET_ACTIVE_WINDOW(WINDOW): window id # 0x3a00007\n",
                     STATE: "_NET_WM_STATE(ATOM) = _NET_WM_STATE_FULLSCREEN, _NET_WM_STATE_FOCUSED\n"}):
            self.assertTrue(linux.is_fullscreen())

    def test_fullscreen_false_when_not_fullscreen(self):
        with fake_x({ACTIVE: "_NET_ACTIVE_WINDOW(WINDOW): window id # 0x3a00007\n",
                     STATE: "_NET_WM_STATE(ATOM) = _NET_WM_STATE_MAXIMIZED_VERT, _NET_WM_STATE_MAXIMIZED_HORZ\n"}):
            self.assertFalse(linux.is_fullscreen())

    def test_fullscreen_false_when_xprop_missing(self):
        with fake_x({}):
            self.assertFalse(linux.is_fullscreen())

    def test_fullscreen_false_when_active_window_is_zero(self):
        # Wayland-native app focused (XWayland sees no active window)
        with fake_x({ACTIVE: "_NET_ACTIVE_WINDOW(WINDOW): window id # 0x0\n"}):
            self.assertFalse(linux.is_fullscreen())

    def test_run_returns_none_for_missing_program(self):
        self.assertIsNone(linux._run(["oh-my-batteries-no-such-program"]))


class WorkArea(unittest.TestCase):
    def setUp(self):
        linux.set_screen_size(1920, 1080)

    def test_work_area_parses_xprop(self):
        with fake_x({WORKAREA: "_NET_WORKAREA(CARDINAL) = 70, 27, 1850, 1053, 70, 27, 1850, 1053\n"}):
            self.assertEqual(linux.work_area(), (70, 27, 1920, 1080))

    def test_work_area_clipped_to_primary_monitor(self):
        # two monitors side by side: the union work area spans both; the pop-up stays on the primary one
        with fake_x({WORKAREA: "_NET_WORKAREA(CARDINAL) = 0, 32, 3840, 1048\n",
                     MONITORS: "Monitors: 2\n 0: +HDMI-1 1920/527x1080/296+0+0  HDMI-1\n"
                               " 1: +*DP-1 1920/527x1080/296+1920+0  DP-1\n"}):
            self.assertEqual(linux.work_area(), (1920, 32, 3840, 1080))

    def test_work_area_falls_back_to_screen_size(self):
        with fake_x({}):
            self.assertEqual(linux.work_area(), (0, 0, 1920, 1080))


class ShapeMask(unittest.TestCase):
    def test_mask_bits_are_lsb_first_with_padded_rows(self):
        from PIL import Image
        img = Image.new("RGBA", (10, 2), (0, 0, 0, 0))
        img.putpixel((0, 0), (28, 28, 30, 255))   # row 0: bit 0 of byte 0
        img.putpixel((9, 0), (28, 28, 30, 1))     # row 0: bit 1 of byte 1
        img.putpixel((8, 1), (255, 0, 0, 255))    # row 1: bit 0 of byte 1
        self.assertEqual(linux._shape_mask(img, 1), bytes([0b01, 0b10, 0b00, 0b01]))
        self.assertEqual(linux._shape_mask(img, 128), bytes([0b01, 0b00, 0b00, 0b01]))


@unittest.skipUnless(sys.platform.startswith("linux") and os.environ.get("DISPLAY") and shutil.which("xwininfo"),
                     "needs an X display and xwininfo")
class PaintOnScreen(unittest.TestCase):
    def test_paint_draws_the_card_and_cuts_the_outer_window(self):
        # Tk puts every toplevel inside a wrapper window; left square, it shows black corners behind the card
        import tkinter as tk
        from PIL import Image, ImageGrab
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        win = linux.popup_window(root)
        win.overrideredirect(True)
        win.geometry("40x30+10+10")
        win.update()
        img = Image.new("RGBA", (40, 30), (200, 100, 50, 255))
        img.paste((0, 0, 0, 0), (0, 0, 40, 5))  # the top 5 rows are transparent
        linux.paint(win, img)
        win.lift()
        win.update()

        def xwininfo(wid, what):
            return subprocess.run(["xwininfo", "-id", wid, what], capture_output=True, text=True).stdout
        tree = xwininfo(hex(win.winfo_id()), "-tree")
        wrapper = re.search(r"Parent window id: (0x[0-9a-f]+)", tree).group(1)
        self.assertIn("Window shape extents:  40x25+0+5", xwininfo(wrapper, "-shape"))
        if not os.environ.get("WAYLAND_DISPLAY"):  # a real X server: look at the pixels too
            shot = ImageGrab.grab(bbox=(10, 10, 50, 40), xdisplay=os.environ["DISPLAY"])
            self.assertEqual(shot.getpixel((20, 15))[:3], (200, 100, 50))


class FakeIcon:
    def __init__(self):
        self.detached, self.visible = False, False

    def run_detached(self):
        self.detached = True


def icon_from(module):
    return type("Icon", (FakeIcon,), {"__module__": module})()


class FakeRoot:
    def __init__(self):
        self.scheduled = []

    def after(self, ms, fn):
        self.scheduled.append((ms, fn))


class Tray(unittest.TestCase):
    def setUp(self):
        quiet = mock.patch("sys.stderr", new_callable=io.StringIO)  # start_tray's hints
        quiet.start()
        self.addCleanup(quiet.stop)

    def fake_glib(self, pending):
        """A gi.repository.GLib whose default context has `pending` events waiting."""
        ctx = mock.Mock()
        ctx.iteration.side_effect = lambda may_block: pending.pop() if pending else False
        glib = mock.Mock()
        glib.MainContext.default.return_value = ctx
        repo = mock.Mock(GLib=glib)
        return mock.patch.dict(sys.modules, {"gi": mock.Mock(repository=repo), "gi.repository": repo}), ctx

    def test_titles_fit_the_xorg_backend(self):
        # pystray's xorg backend encodes titles as latin-1
        xorg = mock.patch.dict(sys.modules, {"pystray": mock.Mock(Icon=icon_from("pystray._xorg").__class__)})
        other = mock.patch.dict(sys.modules, {"pystray": mock.Mock(Icon=icon_from("pystray._appindicator").__class__)})
        text = "Fone: não lido — procurando… ⚡"
        with xorg:
            linux.tray_text(text).encode("latin-1")
            self.assertIn("não lido - procurando...", linux.tray_text(text))
        with other:
            self.assertEqual(linux.tray_text(text), text)

    def test_missing_typelib_falls_back_to_xorg(self):
        # with PyGObject but no Gtk/AppIndicator typelib, pystray raises ValueError instead of trying the next backend
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "pystray.py"), "w") as f:
                f.write("import os\nif os.environ.get('PYSTRAY_BACKEND') != 'xorg':\n"
                        "    raise ValueError('Namespace Gtk not available')\n")
            code = ("import os; from oh_my_batteries.system import linux; m = linux.load_pystray(); "
                    "print(m.__name__, os.environ.get('PYSTRAY_BACKEND'))")
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            env = {**os.environ, "PYTHONPATH": os.pathsep.join([d, root])}
            env.pop("PYSTRAY_BACKEND", None)
            done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=root)
        self.assertEqual(done.stdout.split(), ["pystray", "None"], done.stderr)

    def hints(self, icons, watcher):
        """What start_tray prints when the session has / lacks a tray host."""
        patch, _ctx = self.fake_glib([])
        with patch, mock.patch.object(linux, "_tray_host", return_value=watcher), \
             mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            linux.start_tray(icons, FakeRoot())
        return err.getvalue().splitlines()

    def test_without_a_tray_host_one_hint_is_printed(self):
        two = [icon_from("pystray._appindicator"), icon_from("pystray._appindicator")]
        self.assertEqual(len(self.hints(two, watcher=False)), 1)
        self.assertEqual(self.hints(two, watcher=True), [])

    def test_xorg_backend_prints_one_hint(self):
        self.assertEqual(len(self.hints([icon_from("pystray._xorg"), icon_from("pystray._xorg")], watcher=True)), 1)

    def test_start_tray_starts_every_icon(self):
        icons = [icon_from("pystray._xorg"), icon_from("pystray._xorg")]
        linux.start_tray(icons, FakeRoot())
        self.assertTrue(all(i.detached for i in icons))

    def test_start_tray_leaves_visibility_to_pystray(self):
        # pystray's default setup shows the icon once its backend is ready; setting it earlier races the
        # xorg backend's own thread (AttributeError: no attribute '_thread')
        icons = [icon_from("pystray._xorg")]
        linux.start_tray(icons, FakeRoot())
        self.assertFalse(icons[0].visible)

    def test_xorg_backend_needs_no_glib_pump(self):
        root = FakeRoot()
        linux.start_tray([icon_from("pystray._xorg")], root)
        self.assertEqual(root.scheduled, [])

    def test_appindicator_backend_runs_glib_in_the_tk_loop(self):
        root = FakeRoot()
        patch, ctx = self.fake_glib([True, True])
        with patch:
            linux.start_tray([icon_from("pystray._appindicator")], root)
        self.assertEqual(ctx.iteration.call_count, 3)  # two pending events, then nothing left
        ctx.iteration.assert_called_with(False)  # never blocks the Tk loop
        self.assertEqual(len(root.scheduled), 1)
        ms, again = root.scheduled[0]
        self.assertLessEqual(ms, 100)
        with patch:
            again()  # keeps rescheduling itself
        self.assertEqual(len(root.scheduled), 2)


class OpenTextFile(unittest.TestCase):
    def test_open_text_file_uses_xdg_open(self):
        with mock.patch.object(linux.shutil, "which", return_value="/usr/bin/xdg-open"), \
             mock.patch.object(linux.subprocess, "Popen") as popen:
            linux.open_text_file("/home/u/.config/oh-my-batteries/config.toml")
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/xdg-open", "/home/u/.config/oh-my-batteries/config.toml"])

    def test_open_text_file_without_xdg_open_does_not_raise(self):
        with mock.patch.object(linux.shutil, "which", return_value=None), \
             mock.patch.object(linux.subprocess, "Popen") as popen:
            linux.open_text_file("/x/config.toml")
        popen.assert_not_called()


@unittest.skipUnless(sys.platform.startswith("linux"), "flock is Linux-only")
class SingleInstance(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        patcher = mock.patch.dict(os.environ, {"OMB_HOME": self._tmp.name})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_second_acquire_times_out_while_first_held(self):
        first = linux.acquire_single_instance("t", wait_seconds=0)
        self.addCleanup(first.close)
        self.assertIsNotNone(first)
        self.assertIsNone(linux.acquire_single_instance("t", wait_seconds=0.3))

    def test_acquire_succeeds_after_release(self):
        linux.acquire_single_instance("t", wait_seconds=0).close()
        second = linux.acquire_single_instance("t", wait_seconds=0.3)
        self.addCleanup(second.close)
        self.assertIsNotNone(second)

    def test_stale_lock_file_does_not_block(self):
        with open(os.path.join(self._tmp.name, "t.lock"), "w") as f:
            f.write("12345\n")
        handle = linux.acquire_single_instance("t", wait_seconds=0)
        self.addCleanup(handle.close)
        self.assertIsNotNone(handle)
