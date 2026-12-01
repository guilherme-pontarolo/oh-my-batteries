import math
import os
import struct
import subprocess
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
    def setUp(self):
        patcher = mock.patch.object(sound.system, "play_wav")
        self.play_wav = patcher.start()
        self.addCleanup(patcher.stop)

    def test_play_none_is_noop(self):
        sound.play(None, cfg())
        self.play_wav.assert_not_called()

    def test_play_hands_the_resolved_file_to_the_system(self):
        sound.play("low", cfg())
        self.play_wav.assert_called_once_with(bundled("low"))

    def test_play_disabled_is_silent(self):
        sound.play("low", cfg(enabled=False))
        self.play_wav.assert_not_called()

    def test_play_swallows_errors(self):
        self.play_wav.side_effect = RuntimeError("no audio device")
        sound.play("low", cfg())
        sound.play("low", cfg(low=123))  # nonsense in config.toml


@unittest.skipUnless(sys.platform == "win32", "winsound is Windows-only")
class WindowsPlayWav(unittest.TestCase):
    def test_windows_play_wav_is_async(self):
        from oh_my_batteries.system import windows
        with mock.patch.object(windows, "winsound") as ws:
            ws.SND_FILENAME, ws.SND_ASYNC, ws.SND_NODEFAULT = 1, 2, 4
            windows.play_wav("x.wav")
        ws.PlaySound.assert_called_once_with("x.wav", 7)


class LinuxPlayWav(unittest.TestCase):
    """Runs on any OS: the player lookup and the process start are mocked."""

    def play(self, available):
        from oh_my_batteries.system import linux
        which = lambda name: f"/usr/bin/{name}" if name in available else None  # noqa: E731
        with mock.patch.object(linux.shutil, "which", side_effect=which), \
             mock.patch.object(linux.subprocess, "Popen") as popen:
            linux.play_wav("/s/low.wav")
        return popen

    def test_linux_play_wav_prefers_paplay(self):
        popen = self.play({"paplay", "pw-play", "aplay"})
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/paplay", "/s/low.wav"])

    def test_linux_play_wav_uses_pw_play_without_paplay(self):
        popen = self.play({"pw-play", "aplay"})
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/pw-play", "/s/low.wav"])

    def test_linux_play_wav_falls_back_to_aplay(self):
        popen = self.play({"aplay"})
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/aplay", "-q", "/s/low.wav"])

    def test_linux_play_wav_without_player_is_silent(self):
        self.play(set()).assert_not_called()

    def test_linux_play_wav_does_not_wait_or_print(self):
        popen = self.play({"paplay"})
        kwargs = popen.call_args.kwargs
        self.assertEqual(kwargs["stdout"], subprocess.DEVNULL)
        self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
        popen.return_value.wait.assert_not_called()


if __name__ == "__main__":
    unittest.main()
