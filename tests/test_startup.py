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

    def test_enable_disable_roundtrip(self):
        startup.enable()
        self.assertTrue(startup.is_enabled())
        startup.disable()
        self.assertFalse(startup.is_enabled())


if __name__ == "__main__":
    unittest.main()
