"""Desenho no estilo do widget "Baterias" do iOS: anel de progresso com o símbolo do aparelho no meio.

Para um aparelho novo com outro formato, adicione uma função de desenho em GLYPHS.
"""
import math

from PIL import Image, ImageDraw, ImageFont

from . import system

GREEN, YELLOW, RED = (52, 199, 89, 255), (255, 204, 0, 255), (255, 69, 58, 255)
TRACK, WHITE, GREY = (64, 64, 68, 255), (255, 255, 255, 255), (142, 142, 147, 255)
BG = (28, 28, 30, 255)
KEY = (1, 1, 1)  # cor que vira transparente na janela do pop-up


def _font(size, bold=False):
    for path in system.system_font_paths(bold):
        try:
            # BASIC, never raqm: on Linux the tray loads GTK, whose FreeType replaces Pillow's own, and raqm
            # then returns garbage widths (invisible text or DecompressionBombError)
            return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)
        except OSError:
            continue
    return ImageFont.load_default()


def level_color(pct):
    if pct is None:
        return GREY
    return RED if pct <= 15 else YELLOW if pct <= 30 else GREEN


# ------------------------------------------------------------------ símbolos
def _glyph_mouse(d, cx, cy, s, color, w):
    bw, bh = s * 0.62, s
    x0, y0 = cx - bw / 2, cy - bh / 2
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=bw / 2, outline=color, width=w)
    d.line((cx, y0 + w, cx, y0 + bh * 0.36), fill=color, width=w)
    d.line((x0 + w, y0 + bh * 0.36, x0 + bw - w, y0 + bh * 0.36), fill=color, width=w)


def _glyph_headset(d, cx, cy, s, color, w):
    r = s * 0.46
    top = cy - s * 0.42
    d.arc((cx - r, top, cx + r, top + 2 * r), 180, 360, fill=color, width=w)
    d.line((cx - r + w / 2, top + r, cx - r + w / 2, cy + s * 0.18), fill=color, width=w)
    d.line((cx + r - w / 2, top + r, cx + r - w / 2, cy + s * 0.18), fill=color, width=w)
    cw, ch = s * 0.26, s * 0.42
    for x0 in (cx - r - w * 0.2, cx + r - cw + w * 0.2):
        d.rounded_rectangle((x0, cy + s * 0.08, x0 + cw, cy + s * 0.08 + ch), radius=cw * 0.35, fill=color)


GLYPHS = {"mouse": _glyph_mouse, "headset": _glyph_headset}


def _bolt(d, cx, cy, h, fill, outline=None, ow=0):
    k = h / 10
    pts = [(cx + 1.2 * k, cy - 5 * k), (cx - 3.2 * k, cy + 0.8 * k), (cx - 0.2 * k, cy + 0.8 * k),
           (cx - 1.2 * k, cy + 5 * k), (cx + 3.2 * k, cy - 0.8 * k), (cx + 0.2 * k, cy - 0.8 * k)]
    d.polygon(pts, fill=fill, outline=outline, width=ow)


def render_ring(pct, charging, glyph, size, stroke=0.11, glyph_scale=0.40, disk=None):
    """Anel de bateria. Desenha em 4x e reduz (antialias). pct=None → anel vazio e símbolo cinza."""
    S = size * 4
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    sw = max(4, int(S * stroke))
    box = (sw // 2, sw // 2, S - sw // 2 - 1, S - sw // 2 - 1)
    color = level_color(pct)
    if disk is not None:
        d.ellipse((0, 0, S - 1, S - 1), fill=disk)
    d.ellipse(box, outline=TRACK, width=sw)
    if pct:
        start, end = -90, -90 + 360 * min(pct, 100) / 100
        d.arc(box, start, end, fill=color, width=sw)
        R, c = (box[2] - box[0]) / 2 - sw / 2, S / 2
        for ang in (start, end):  # pontas arredondadas
            a = math.radians(ang)
            x, y = c + R * math.cos(a), c + R * math.sin(a)
            d.ellipse((x - sw / 2, y - sw / 2, x + sw / 2, y + sw / 2), fill=color)
    draw = GLYPHS.get(glyph, _glyph_mouse)
    draw(d, S / 2, S / 2, S * glyph_scale, WHITE if pct is not None else GREY,
         max(3, int(S * 0.045 * glyph_scale / 0.40)))
    if charging:  # raio num vão no topo do anel
        bh = sw * 2.2
        d.ellipse((S / 2 - bh * 0.45, sw / 2 - bh * 0.55, S / 2 + bh * 0.45, sw / 2 + bh * 0.55), fill=disk or BG)
        _bolt(d, S / 2, sw / 2, bh, fill=color)
    return img.resize((size, size), Image.LANCZOS)


def tray_icon(pct, charging, glyph):
    """Ícone da bandeja: anel grosso sobre disco escuro, para ler bem em 16–24 px."""
    return render_ring(pct, charging, glyph, 64, stroke=0.17, glyph_scale=0.50, disk=BG)


def render_card(items, message=None, scale=1.0):
    """Pop-up: um anel por item, % embaixo e, se houver, uma linha de mensagem.

    items: lista de dicts {glyph, pct, charging, online, name}
    Retorna imagem RGB com a cor KEY nos cantos (fica transparente na janela).
    """
    ring, cell, pad = int(46 * scale), int(62 * scale), int(12 * scale)
    pct_h = int(22 * scale)
    msg_lines = message.split("\n") if message else []
    msg_h = int(15 * scale) * len(msg_lines) + (int(6 * scale) if msg_lines else 0)
    W = max(pad * 2 + cell * len(items), int(190 * scale) if msg_lines else 0)
    H = pad + ring + pct_h + msg_h + int(8 * scale)
    SS = 3
    img = Image.new("RGBA", (W * SS, H * SS), KEY + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W * SS - 1, H * SS - 1), radius=int(16 * scale * SS), fill=BG)
    f_pct = _font(int(14 * scale * SS))
    f_msg = _font(int(11.5 * scale * SS))
    x0 = (W - cell * len(items)) / 2
    for i, it in enumerate(items):
        cx = (x0 + cell * i + cell / 2) * SS
        pct = it["pct"]
        txt = f"{pct}%" if pct is not None else "—"
        w = d.textlength(txt, font=f_pct)
        d.text((cx - w / 2, (pad + ring + 3 * scale) * SS), txt, font=f_pct, fill=WHITE if it["online"] else GREY)
    y = (pad + ring + pct_h + 2 * scale) * SS
    for line in msg_lines:
        w = d.textlength(line, font=f_msg)
        d.text(((W * SS - w) / 2, y), line, font=f_msg, fill=(200, 200, 205, 255))
        y += 15 * scale * SS
    img = img.resize((W, H), Image.LANCZOS)
    for i, it in enumerate(items):
        r = render_ring(it["pct"] if it["online"] else None, it["charging"] and it["online"], it["glyph"], ring)
        img.alpha_composite(r, (int(x0 + cell * i + (cell - ring) / 2), pad))
    out = Image.new("RGBA", img.size, KEY + (255,))
    out.alpha_composite(img)
    return out.convert("RGB")
