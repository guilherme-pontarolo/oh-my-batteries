import math
import os
import struct
import sys
import tempfile
import unittest
import wave
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import config, paths, sound  # noqa: E402

KINDS = ("low", "critical", "charged")


def cfg(**overrides):
    return {"sound": {**config.DEFAULTS["sound"], **overrides}}


def bundled(kind):
    return os.path.join(paths.APP_DIR, "sounds", f"{kind}.wav")


class Bundled(unittest.TestCase):
    def test_bundled_files_valid(self):
        for kind in KINDS:
            with self.subTest(kind), wave.open(bundled(kind), "rb") as w:
                self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, 44100))
                self.assertTrue(0.2 <= w.getnframes() / w.getframerate() <= 1.5)
                data = w.readframes(w.getnframes())
                samples = struct.unpack(f"<{w.getnframes()}h", data)
                peak_db = 20 * math.log10(max(map(abs, samples)) / 32767)
                self.assertTrue(-20 <= peak_db <= -11, peak_db)  # gentle, but still audible
                self.assertLess(abs(samples[0]), 50)  # soft start
                self.assertLess(abs(samples[-1]), 50)  # ends in silence (no click)


class Resolve(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = tmp.name
        env = mock.patch.dict(os.environ, {"OMB_HOME": self.home})
        env.start()
        self.addCleanup(env.stop)
        self.mine = os.path.join(self.home, "mine.wav")
        open(self.mine, "wb").close()

    def test_resolve_default(self):
        self.assertEqual(sound.resolve("low", cfg()), bundled("low"))
        self.assertTrue(os.path.exists(bundled("low")))

    def test_resolve_disabled(self):
        self.assertIsNone(sound.resolve("low", cfg(enabled=False)))

    def test_resolve_custom(self):
        self.assertEqual(sound.resolve("critical", cfg(critical=self.mine)), self.mine)

    def test_resolve_custom_relative_to_user_dir(self):
        self.assertEqual(sound.resolve("low", cfg(low="mine.wav")), self.mine)

    def test_resolve_custom_expands_variables(self):
        self.assertEqual(sound.resolve("low", cfg(low=os.path.join("$OMB_HOME", "mine.wav"))), self.mine)

    def test_resolve_missing_custom_falls_back(self):
        missing = os.path.join(self.home, "nope.wav")
        self.assertEqual(sound.resolve("critical", cfg(critical=missing)), bundled("critical"))


class Play(unittest.TestCase):
    def test_play_none_is_noop(self):
        with mock.patch.object(sound, "winsound") as ws:
            sound.play(None, cfg())
        ws.PlaySound.assert_not_called()

    def test_play_is_async(self):
        with mock.patch.object(sound, "winsound") as ws:
            ws.SND_FILENAME, ws.SND_ASYNC, ws.SND_NODEFAULT = 1, 2, 4
            sound.play("low", cfg())
        ws.PlaySound.assert_called_once_with(bundled("low"), 7)

    def test_play_swallows_errors(self):
        with mock.patch.object(sound, "winsound") as ws:
            ws.SND_FILENAME, ws.SND_ASYNC, ws.SND_NODEFAULT = 1, 2, 4
            ws.PlaySound.side_effect = RuntimeError("no audio device")
            sound.play("low", cfg())
            sound.play("low", cfg(low=123))  # nonsense in config.toml

    def test_play_without_winsound(self):
        with mock.patch.object(sound, "winsound", None):
            sound.play("low", cfg())


if __name__ == "__main__":
    unittest.main()
