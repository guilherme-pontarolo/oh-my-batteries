"""The pop-up card picks a system font and never fails when none is found."""
import io
import os
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from oh_my_batteries import render  # noqa: E402
from oh_my_batteries.system import linux  # noqa: E402


class Font(unittest.TestCase):
    def test_font_falls_back_when_no_paths_exist(self):
        with mock.patch.object(render.system, "system_font_paths", return_value=[]):
            font = render._font(12)
        self.assertGreater(ImageDraw.Draw(Image.new("RGBA", (10, 10))).textlength("85%", font=font), 0)

    def test_font_uses_first_path_that_loads(self):
        def truetype(path, size, **_kwargs):
            if path == "/missing.ttf":
                raise OSError("cannot open resource")
            return f"font:{path}:{size}"

        with mock.patch.object(render.system, "system_font_paths", return_value=["/missing.ttf", "/a.ttf", "/b.ttf"]), \
             mock.patch.object(render.ImageFont, "truetype", side_effect=truetype):
            self.assertEqual(render._font(14, bold=True), "font:/a.ttf:14")

    def test_font_never_uses_raqm(self):
        # GTK (tray on Linux) swaps the FreeType under Pillow, and raqm then measures text as ~500,000 px wide
        default = ImageFont.load_default()
        path = default.path if isinstance(default.path, str) else io.BytesIO(default.font_bytes)
        with mock.patch.object(render.system, "system_font_paths", return_value=[path]):
            self.assertEqual(render._font(12).layout_engine, ImageFont.Layout.BASIC)
        with mock.patch.object(render.system, "system_font_paths", return_value=[]):
            self.assertEqual(render._font(12).layout_engine, ImageFont.Layout.BASIC)

    def test_font_asks_for_bold_when_bold(self):
        with mock.patch.object(render.system, "system_font_paths", return_value=[]) as paths:
            render._font(12, bold=True)
        paths.assert_called_once_with(True)


class LinuxFontPaths(unittest.TestCase):
    def test_fc_match_result_comes_first(self):
        done = subprocess.CompletedProcess([], 0, stdout="/usr/share/fonts/x/Ubuntu-B.ttf")
        with mock.patch.object(linux.shutil, "which", return_value="/usr/bin/fc-match"), \
             mock.patch.object(linux.subprocess, "run", return_value=done) as run:
            found = linux.system_font_paths(True)
        self.assertEqual(found[0], "/usr/share/fonts/x/Ubuntu-B.ttf")
        self.assertIn("sans:bold", run.call_args.args[0])
        self.assertIn("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", found)

    def test_without_fc_match_uses_dejavu(self):
        with mock.patch.object(linux.shutil, "which", return_value=None):
            self.assertEqual(linux.system_font_paths(False), [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf"])

    def test_fc_match_failure_is_ignored(self):
        with mock.patch.object(linux.shutil, "which", return_value="/usr/bin/fc-match"), \
             mock.patch.object(linux.subprocess, "run", side_effect=OSError("boom")):
            self.assertEqual(linux.system_font_paths(False)[0], "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
