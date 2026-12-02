"""Devices talk to hidapi through the kernel's hidraw driver on Linux (never libusb, which would detach the
mouse/headset driver and reports no usage pages)."""
import ast
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import hid  # noqa: F401
except ImportError:  # hidapi not installed
    hid = None
else:
    from oh_my_batteries.devices import _hid, mchose_v9pro, redragon_m711


@unittest.skipIf(hid is None, "needs hidapi")
class HidBackend(unittest.TestCase):
    def test_imports_are_plain_statements(self):
        # PyInstaller only bundles what it can see: with importlib the Windows build shipped without hid and crashed
        with open(_hid.__file__, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        names = {a.name for node in ast.walk(tree) if isinstance(node, ast.Import) for a in node.names}
        self.assertLessEqual({"hid", "hidraw"}, names)

    def test_devices_use_the_platform_module(self):
        expected = "hidraw" if sys.platform.startswith("linux") else "hid"
        for module in (mchose_v9pro, redragon_m711):
            with self.subTest(module.__name__):
                self.assertEqual(module.hid.__name__, expected)
