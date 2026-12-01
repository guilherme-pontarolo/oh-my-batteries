import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import startup  # noqa: E402


class LaunchCommand(unittest.TestCase):
    def test_launch_command_quoted_source(self):
        with mock.patch.object(startup.sys, "frozen", False, create=True):
            cmd = startup.launch_command()
        self.assertTrue(cmd.startswith('"'))
        self.assertTrue(cmd.endswith('run.pyw"'))

    def test_launch_command_frozen(self):
        with mock.patch.object(startup.sys, "frozen", True, create=True), \
             mock.patch.object(startup.sys, "executable", r"C:\A B\OhMyBatteries.exe"):
            self.assertEqual(startup.launch_command(), '"C:\\A B\\OhMyBatteries.exe"')


class Refresh(unittest.TestCase):
    """The Run entry is only rewritten when it points somewhere else (no registry access here)."""

    def refresh(self, registered):
        with mock.patch.object(startup.os.path, "exists", return_value=False), \
             mock.patch.object(startup, "registered_command", return_value=registered, create=True), \
             mock.patch.object(startup, "is_enabled", return_value=registered is not None), \
             mock.patch.object(startup, "launch_command", return_value='"C:\\new.exe"'), \
             mock.patch.object(startup, "enable") as enable:
            startup.refresh()
        return enable

    def test_up_to_date_entry_is_not_rewritten(self):
        self.refresh('"C:\\new.exe"').assert_not_called()

    def test_outdated_entry_is_updated(self):
        self.refresh('"C:\\old.exe"').assert_called_once_with()

    def test_disabled_stays_disabled(self):
        self.refresh(None).assert_not_called()


class LinuxAutostart(unittest.TestCase):
    """XDG autostart entry (~/.config/autostart/oh-my-batteries.desktop); runs on any OS with the backend forced."""

    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        for patcher in (mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": self._tmp.name}),
                        mock.patch.object(startup.system, "BACKEND", "linux")):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.entry = os.path.join(self._tmp.name, "autostart", "oh-my-batteries.desktop")

    def test_linux_is_enabled_false_without_file(self):
        self.assertFalse(startup.is_enabled())
        self.assertIsNone(startup.registered_command())

    def test_linux_enable_writes_desktop_file(self):
        startup.enable()
        with open(self.entry, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("[Desktop Entry]", text)
        self.assertIn("Type=Application", text)
        self.assertIn(f"Exec={startup.launch_command()}\n", text)
        self.assertTrue(startup.is_enabled())
        self.assertEqual(startup.registered_command(), startup.launch_command())

    def test_linux_disable_removes_it(self):
        startup.enable()
        startup.disable()
        self.assertFalse(os.path.exists(self.entry))
        startup.disable()  # already off: no error

    def test_linux_refresh_only_rewrites_when_exec_changed(self):
        startup.enable()
        with mock.patch.object(startup, "enable") as enable:
            startup.refresh()
        enable.assert_not_called()
        with mock.patch.object(startup, "launch_command", return_value='"/new/python" -m oh_my_batteries'):
            startup.refresh()
            self.assertEqual(startup.registered_command(), '"/new/python" -m oh_my_batteries')

    def test_apply_installer_corner_none_on_linux(self):
        self.assertIsNone(startup.apply_installer_corner())

    def test_linux_menu_label_says_login(self):
        self.assertEqual(startup.menu_key(), "menu.startup.linux")

    def test_linux_launch_from_installed_package_uses_dash_m(self):
        with mock.patch.object(startup.sys, "frozen", False, create=True), \
             mock.patch.object(startup.os.path, "exists", return_value=False):
            self.assertEqual(startup.launch_args(), [startup.sys.executable, "-m", "oh_my_batteries"])

    def test_launch_command_quotes_every_arg(self):
        with mock.patch.object(startup, "launch_args", return_value=["/a b/python", "-m", "oh_my_batteries"]):
            self.assertEqual(startup.launch_command(), '"/a b/python" "-m" "oh_my_batteries"')


class MenuLabel(unittest.TestCase):
    def test_both_startup_labels_are_translated(self):
        from oh_my_batteries import i18n
        for key in ("menu.startup", "menu.startup.linux"):
            self.assertIn(key, i18n.EN)
            self.assertIn(key, i18n.PT)

    def test_windows_menu_label_unchanged(self):
        with mock.patch.object(startup.system, "BACKEND", "windows"):
            self.assertEqual(startup.menu_key(), "menu.startup")


@unittest.skipUnless(sys.platform == "win32", "registry is Windows-only")
class Registry(unittest.TestCase):
    def setUp(self):
        self._name = startup.VALUE_NAME
        startup.VALUE_NAME = "OhMyBatteriesTest"

    def tearDown(self):
        startup.disable()
        startup.VALUE_NAME = self._name

    def test_enable_creates_missing_run_key(self):
        # fresh profiles (and CI runners) may not have the Run key yet
        import winreg
        original = startup.RUN_KEY
        startup.RUN_KEY = r"Software\OhMyBatteriesTest\MissingRun"
        try:
            startup.enable()
            self.assertTrue(startup.is_enabled())
        finally:
            startup.disable()
            startup.RUN_KEY = original
            for sub in (r"Software\OhMyBatteriesTest\MissingRun", r"Software\OhMyBatteriesTest"):
                try:
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
                except OSError:
                    pass

    def test_enable_disable_roundtrip(self):
        startup.enable()
        self.assertTrue(startup.is_enabled())
        startup.disable()
        self.assertFalse(startup.is_enabled())


@unittest.skipUnless(sys.platform == "win32", "registry is Windows-only")
class InstallerCorner(unittest.TestCase):
    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory()
        os.environ["OMB_HOME"] = self._tmp.name
        self._key = startup.SETTINGS_KEY
        startup.SETTINGS_KEY = r"Software\OhMyBatteriesTest"

    def tearDown(self):
        import winreg
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, startup.SETTINGS_KEY)
        except OSError:
            pass
        startup.SETTINGS_KEY = self._key
        os.environ.pop("OMB_HOME", None)
        self._tmp.cleanup()

    def _set(self, value):
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, startup.SETTINGS_KEY) as k:
            winreg.SetValueEx(k, "InstallerCorner", 0, winreg.REG_SZ, value)

    def test_applies_corner_once_and_keeps_other_settings(self):
        from oh_my_batteries import paths
        cfg = paths.ensure_user_config()
        with open(cfg, "a", encoding="utf-8") as f:
            f.write("# minha nota — mantida\n")
        self._set("top-left")
        self.assertEqual(startup.apply_installer_corner(), "top-left")
        with open(cfg, encoding="utf-8") as f:
            text = f.read()
        self.assertIn('corner = "top-left"', text)
        self.assertIn("# minha nota — mantida", text)
        self.assertIsNone(startup.apply_installer_corner())  # consumed

    def test_ignores_invalid_corner(self):
        self._set("middle")
        self.assertIsNone(startup.apply_installer_corner())


if __name__ == "__main__":
    unittest.main()
