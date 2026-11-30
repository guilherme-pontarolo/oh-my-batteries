import os
import sys
import tempfile
import tomllib
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import config  # noqa: E402


class SoundConfig(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "config.toml")

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self):
        with open(self.path, encoding="utf-8") as f:
            return f.read()

    def test_sound_defaults(self):
        self.write("poll_interval = 30\n")
        self.assertEqual(config.load(self.path)["sound"],
                         {"enabled": True, "low": "", "critical": "", "charged": ""})

    def test_save_sound_enabled_rewrites_line(self):
        self.write("[sound]\nenabled = true  # c\n")
        config.save_sound_enabled(False, self.path)
        self.assertIs(config.load(self.path)["sound"]["enabled"], False)
        self.assertIn("# c", self.read())
        config.save_sound_enabled(True, self.path)
        self.assertIs(config.load(self.path)["sound"]["enabled"], True)

    def test_save_sound_enabled_appends_section(self):
        self.write("poll_interval = 30")  # no trailing newline
        config.save_sound_enabled(False, self.path)
        cfg = config.load(self.path)
        self.assertIs(cfg["sound"]["enabled"], False)
        self.assertEqual(cfg["poll_interval"], 30)

    def test_save_sound_enabled_inserts_missing_line(self):
        self.write('[sound]\nlow = "a.wav"\n[devices]\nx = true\n')
        config.save_sound_enabled(False, self.path)
        data = tomllib.loads(self.read())
        self.assertEqual(data["sound"], {"enabled": False, "low": "a.wav"})
        self.assertEqual(data["devices"], {"x": True})

    def test_save_sound_enabled_scoped_to_section(self):
        self.write("[other]\nenabled = true\n[sound]\nenabled = true\n[later]\nenabled = true\n")
        config.save_sound_enabled(False, self.path)
        data = tomllib.loads(self.read())
        self.assertIs(data["other"]["enabled"], True)
        self.assertIs(data["sound"]["enabled"], False)
        self.assertIs(data["later"]["enabled"], True)

    def test_save_sound_enabled_never_breaks_the_file(self):
        text = "sound = { enabled = true }\n"  # inline table: appending [sound] would be invalid TOML
        self.write(text)
        config.save_sound_enabled(False, self.path)
        self.assertEqual(self.read(), text)

    def test_save_sound_enabled_missing_file(self):
        config.save_sound_enabled(False, self.path)
        self.assertFalse(os.path.exists(self.path))


if __name__ == "__main__":
    unittest.main()
