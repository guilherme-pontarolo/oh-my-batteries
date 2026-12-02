"""The pop-up card has smooth, really transparent corners."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oh_my_batteries import render  # noqa: E402

ITEM = {"id": "m", "name": "Mouse", "glyph": "mouse", "pct": 80, "charging": False, "online": True}


class Card(unittest.TestCase):
    def test_corners_fade_out_without_a_dark_fringe(self):
        for scale in (1.0, 1.5):
            with self.subTest(scale=scale):
                img = render.render_card([ITEM], "Aviso", scale)
                self.assertEqual(img.mode, "RGBA")
                w, h = img.size
                for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
                    self.assertEqual(img.getpixel(xy)[3], 0)
                r = int(16 * scale)
                corner = [img.getpixel((x, y)) for x in range(r) for y in range(r)]
                edge = [p for p in corner if 40 < p[3] < 215]
                self.assertGreater(len(edge), 5)  # antialiased, not a staircase
                for p in edge:  # the card's own colour, only more transparent
                    self.assertTrue(all(abs(a - b) <= 6 for a, b in zip(p[:3], render.BG)), p)

    def test_inside_is_opaque(self):
        img = render.render_card([ITEM], None, 1.0)
        w, h = img.size
        self.assertEqual(img.getpixel((w // 2, 2))[3], 255)
        self.assertEqual(img.getpixel((w // 2, h // 2))[3], 255)


if __name__ == "__main__":
    unittest.main()
