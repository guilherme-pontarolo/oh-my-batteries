"""Writes assets/icon.ico (app + installer icon): green ring with a charging bolt."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from oh_my_batteries.render import BG, GREEN, _bolt, render_ring  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def icon(size):
    S = size * 4
    img = render_ring(100, False, "mouse", S, stroke=0.13, disk=BG)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((S * 0.18, S * 0.18, S * 0.82, S * 0.82), fill=BG)  # cobre o símbolo do mouse
    _bolt(d, S / 2, S / 2, S * 0.48, fill=GREEN)
    img.alpha_composite(layer)
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    out = os.path.join(ROOT, "assets", "icon.ico")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    icon(256).save(out, sizes=[(s, s) for s in sizes])
    icon(256).save(os.path.join(ROOT, "assets", "icon.png"))
    print(out)
