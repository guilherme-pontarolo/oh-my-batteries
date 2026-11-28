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
