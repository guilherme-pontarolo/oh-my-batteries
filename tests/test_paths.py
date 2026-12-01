import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import paths  # noqa: E402
from oh_my_batteries.system import linux  # noqa: E402


class Paths(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self._tmp.name, "home")
        os.environ["OMB_HOME"] = self.home

    def tearDown(self):
        os.environ.pop("OMB_HOME", None)
        self._tmp.cleanup()

    def test_user_dir_honors_env(self):
        self.assertEqual(paths.user_dir(), self.home)
        self.assertTrue(os.path.isdir(self.home))

    def test_ensure_user_config_copies_default(self):
        path = paths.ensure_user_config()
        self.assertEqual(path, os.path.join(self.home, "config.toml"))
        with open(path, encoding="utf-8") as f:
            self.assertIn('corner = "bottom-right"', f.read())

    def test_user_dir_is_under_the_system_config_root(self):
        os.environ.pop("OMB_HOME")
        root = os.path.join(self._tmp.name, "cfg")
        with mock.patch.object(paths.system, "user_config_root", return_value=root):
            self.assertEqual(paths.user_dir(), os.path.join(root, "oh-my-batteries"))

    def test_linux_config_root_uses_xdg_config_home(self):
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": "/x/cfg"}):
            self.assertEqual(linux.user_config_root(), "/x/cfg")

    def test_linux_config_root_falls_back_to_dot_config(self):
        env = {k: v for k, v in os.environ.items() if k != "XDG_CONFIG_HOME"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(linux.user_config_root(), os.path.join(os.path.expanduser("~"), ".config"))

    def test_ensure_user_config_keeps_existing(self):
        os.makedirs(self.home)
        with open(os.path.join(self.home, "config.toml"), "w", encoding="utf-8") as f:
            f.write('language = "en"\n')
        with open(paths.ensure_user_config(), encoding="utf-8") as f:
            self.assertEqual(f.read(), 'language = "en"\n')

    def test_migrate_legacy_moves_files(self):
        old = os.path.join(self._tmp.name, "old")
        os.makedirs(old)
        for name, body in (("estado.json", '{"a": 1}'), ("eventos_fone.log", "x\n"), ("config.toml", 'language = "pt"\n')):
            with open(os.path.join(old, name), "w", encoding="utf-8") as f:
                f.write(body)
        paths.migrate_legacy(old)
        with open(paths.state_file(), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"a": 1}')
        self.assertTrue(os.path.exists(paths.event_log()))
        with open(paths.config_file(), encoding="utf-8") as f:
            self.assertEqual(f.read(), 'language = "pt"\n')
        self.assertFalse(os.path.exists(os.path.join(old, "estado.json")))
        paths.migrate_legacy(old)  # second call: no-op, no error
        with open(paths.state_file(), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"a": 1}')

    def test_prepare_migrates_legacy_config_before_copying_default(self):
        old = os.path.join(self._tmp.name, "old")
        os.makedirs(old)
        with open(os.path.join(old, "config.toml"), "w", encoding="utf-8") as f:
            f.write('language = "en"\n')
        self.assertEqual(paths.prepare_user_data(old), paths.config_file())
        with open(paths.config_file(), encoding="utf-8") as f:
            self.assertEqual(f.read(), 'language = "en"\n')


if __name__ == "__main__":
    unittest.main()
