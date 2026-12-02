"""Every supported device has a udev rule, so Linux users can read it without root."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

RULES = os.path.join(ROOT, "packaging", "linux", "70-oh-my-batteries.rules")

try:
    from oh_my_batteries.devices import ALL
except ImportError:  # hidapi not installed
    ALL = None


def rule_ids():
    with open(RULES, encoding="utf-8") as f:
        text = f.read()
    pairs = re.findall(r'ATTRS\{idVendor\}=="([0-9a-f]{4})",\s*ATTRS\{idProduct\}=="([0-9a-f]{4})"', text)
    return {(int(v, 16), int(p, 16)) for v, p in pairs}


class UdevRules(unittest.TestCase):
    @unittest.skipIf(ALL is None, "needs hidapi")
    def test_every_device_declares_its_usb_ids(self):
        for cls in ALL:
            with self.subTest(cls.id):
                self.assertTrue(cls.usb_ids)

    @unittest.skipIf(ALL is None, "needs hidapi")
    def test_every_device_id_has_a_udev_rule(self):
        covered = rule_ids()
        for cls in ALL:
            for vid, pid in cls.usb_ids:
                with self.subTest(cls.id, usb=f"{vid:04x}:{pid:04x}"):
                    self.assertIn((vid, pid), covered)

    def test_rules_run_before_systemd_applies_uaccess(self):
        # 73-seat-late.rules turns the "uaccess" tag into access; a file sorted after it tags the device too late
        self.assertLess(os.path.basename(RULES), "73-seat-late.rules")
        self.assertTrue(os.path.exists(RULES))

    def test_rules_grant_access_to_the_logged_in_user_only(self):
        with open(RULES, encoding="utf-8") as f:
            rules = [line for line in f if line.strip() and not line.startswith("#")]
        self.assertTrue(rules)
        for line in rules:
            with self.subTest(line=line.strip()):
                self.assertIn('SUBSYSTEM=="hidraw"', line)
                self.assertIn('TAG+="uaccess"', line)
                self.assertNotIn("MODE=", line)  # no world-writable device nodes
