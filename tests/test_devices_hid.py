"""Devices talk to hidapi through the kernel's hidraw driver on Linux (never libusb, which would detach the
mouse/headset driver and reports no usage pages)."""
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
    def test_linux_uses_hidraw(self):
        self.assertEqual(_hid.module_name("linux"), "hidraw")

    def test_windows_uses_hid(self):
        self.assertEqual(_hid.module_name("win32"), "hid")

    def test_devices_use_the_platform_module(self):
        expected = _hid.module_name(sys.platform)
        for module in (mchose_v9pro, redragon_m711):
            with self.subTest(module.__name__):
                self.assertEqual(module.hid.__name__, expected)
