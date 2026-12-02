"""The system package picks the backend for the running OS, and the app modules import on Linux."""
import importlib
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import system  # noqa: E402


class Backend(unittest.TestCase):
    def test_backend_name_windows(self):
        self.assertEqual(system.backend_for("win32"), "windows")

    def test_backend_name_linux(self):
        self.assertEqual(system.backend_for("linux"), "linux")

    def test_current_backend_matches_platform(self):
        self.assertEqual(system.BACKEND, "windows" if sys.platform == "win32" else "linux")

    def test_backend_exports_the_interface(self):
        for name in ("enable_dpi_awareness", "is_fullscreen", "work_area", "make_no_activate", "move_topmost",
                     "open_text_file", "acquire_single_instance", "user_config_root", "ui_language", "play_wav",
                     "system_font_paths", "set_screen_size", "popup_window", "paint", "set_opacity", "start_tray", "load_pystray", "tray_text"):
            self.assertTrue(callable(getattr(system, name)), name)
        self.assertEqual(system.TRAY_TOOLTIP, sys.platform == "win32")


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux import check")
class LinuxImports(unittest.TestCase):
    def test_popup_imports_on_linux(self):
        importlib.import_module("oh_my_batteries.popup")

    def test_app_imports_on_linux(self):
        importlib.import_module("oh_my_batteries.app")
