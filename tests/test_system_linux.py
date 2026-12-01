"""Linux backend (oh_my_batteries/system/linux.py)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries.system import linux  # noqa: E402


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
