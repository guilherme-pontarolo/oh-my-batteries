"""Widget de bateria na bandeja do Windows.

Mouse Redragon M711-PRO (receptor 25A7:FA07 / cabo 25A7:FA08):
  pedido  (feature report, coleção usage_page 0xFF02): 08 04 00.. checksum
  resposta (input report, coleção usage_page 0xFF01):  09 04 00 00 00 02 NIVEL CARREGANDO .. checksum
  NIVEL vai de 0 a 10 (x10 = %); checksum = (0x55 - soma dos 16 bytes) & 0xFF
"""
import json
import os
import sys
import threading
import time

import hid
import pystray
from PIL import Image, ImageDraw, ImageFont

APP_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(APP_DIR, "estado.json")
STARTUP_VBS = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup\BateriaWidget.vbs")
POLL_SECONDS = 60
LOW_PCT = 20


# ---------------------------------------------------------------- leitura HID
def _packet(cmd):
    b = [0x08, cmd] + [0] * 14
    b.append((0x55 - sum(b)) & 0xFF)
    return bytes(b)


def read_redragon_m711():
    """Retorna (porcentagem, carregando) ou None se o mouse não respondeu."""
    devs = hid.enumerate(0x25A7)
    for pid in (0xFA08, 0xFA07):  # cabo primeiro, depois receptor
        cols = {d["usage_page"]: d for d in devs if d["product_id"] == pid and d["interface_number"] == 1}
        if 0xFF02 not in cols or 0xFF01 not in cols:
            continue
        rx, tx = hid.device(), hid.device()
        try:
            rx.open_path(cols[0xFF01]["path"])
            rx.set_nonblocking(True)
            while rx.read(64):  # descarta respostas antigas
                pass
            tx.open_path(cols[0xFF02]["path"])
            if tx.send_feature_report(_packet(0x04)) < 0:
                continue
            deadline = time.time() + 1.5
            while time.time() < deadline:
                r = rx.read(64)
                if r and len(r) >= 8 and r[0] == 0x09 and r[1] == 0x04:
                    level = min(r[6], 10)
                    return level * 10, bool(r[7])
                time.sleep(0.02)
        except OSError:
            pass
        finally:
            rx.close()
            tx.close()
    return None


# ------------------------------------------------------------- previsão / estado
class Tracker:
    """Aprende quantos minutos o mouse leva para subir/descer 10% e faz a previsão."""

    def __init__(self):
        self.s = {"charge_min_per_step": None, "discharge_min_per_step": None}
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                self.s.update(json.load(f))
        except (OSError, ValueError):
            pass
        self.pct = None
        self.charging = None
        self.last_change = None   # momento da última mudança de nível (no mesmo modo)
        self.change_valid = False  # True se last_change foi uma mudança real observada

    def _save(self):
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.s, f)
        except OSError:
            pass

    def _learn(self, key, minutes):
        old = self.s.get(key)
        self.s[key] = minutes if old is None else round(0.6 * old + 0.4 * minutes, 1)
        self._save()

    def update(self, pct, charging):
        now = time.time()
        if self.pct is None or charging != self.charging:
            # começo ou troca de modo: ainda não sabemos quanto tempo já passou no nível atual
            self.last_change, self.change_valid = now, False
        elif pct != self.pct:
            steps = abs(pct - self.pct) / 10
            if self.change_valid and steps == 1:
                minutes = (now - self.last_change) / 60
                if charging and pct > self.pct:
                    self._learn("charge_min_per_step", minutes)
                elif not charging and pct < self.pct:
                    self._learn("discharge_min_per_step", minutes)
            self.last_change, self.change_valid = now, True
        self.pct, self.charging = pct, charging

    def estimate_minutes(self):
        if self.pct is None:
            return None
        if self.charging:
            rate, steps = self.s["charge_min_per_step"], (100 - self.pct) / 10
        else:
            rate, steps = self.s["discharge_min_per_step"], self.pct / 10
        if rate is None or steps <= 0:
            return None
        spent = (time.time() - self.last_change) / 60 if self.change_valid else 0
        return max(steps * rate - min(spent, rate * 0.9), 1)


def fmt_minutes(m):
    m = int(round(m))
    if m < 60:
        return f"{m} min"
    h, mm = divmod(m, 60)
    if h >= 48:
        return f"{h // 24} dias"
    return f"{h}h{mm:02d}"


# ----------------------------------------------------------------------- ícone
def _font(size):
    for name in ("segoeuib.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name), size)
        except OSError:
            continue
    return ImageFont.load_default()


def _draw_glyph(d, kind, color, box):
    """Desenha o símbolo do aparelho dentro de box=(x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    dark = (0, 0, 0, 255)
    if kind == "fone":
        cx, w = (x0 + x1) / 2, x1 - x0
        d.arc((x0 + 3, y0, x1 - 3, y1 + (y1 - y0)), 180, 360, fill=dark, width=8)
        d.arc((x0 + 3, y0, x1 - 3, y1 + (y1 - y0)), 180, 360, fill=color, width=4)
        for cx0 in (x0, x1 - w * 0.3):
            d.rounded_rectangle((cx0, y0 + (y1 - y0) * 0.45, cx0 + w * 0.3, y1), radius=4, fill=color, outline=dark, width=2)
    else:  # mouse: corpo oval com divisão dos botões
        d.rounded_rectangle(box, radius=(x1 - x0) // 2, fill=color, outline=dark, width=2)
        cx = (x0 + x1) // 2
        d.line((cx, y0 + 1, cx, y0 + (y1 - y0) * 0.42), fill=dark, width=2)
        d.line((x0 + 1, y0 + (y1 - y0) * 0.42, x1 - 1, y0 + (y1 - y0) * 0.42), fill=dark, width=2)


def make_icon(pct, charging, kind="mouse"):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if pct is None:
        color, text = (140, 140, 140, 255), "?"
    else:
        color = (220, 60, 60, 255) if pct <= LOW_PCT else (235, 180, 40, 255) if pct <= 40 else (70, 190, 90, 255)
        text = "F" if pct >= 100 else str(pct)
    # símbolo do aparelho na coluna da esquerda, pintado com a cor da bateria
    box = (0, 6, 19, 60) if kind == "mouse" else (0, 14, 22, 54)
    _draw_glyph(d, kind, color, box)
    if charging:  # raio por cima do símbolo
        bx, by = box[0] + (box[2] - box[0]) / 2, box[1] + (box[3] - box[1]) / 2
        bolt = [(bx + 3, by - 18), (bx - 7, by + 2), (bx - 1, by + 2), (bx - 4, by + 18), (bx + 8, by - 3), (bx + 2, by - 3), (bx + 6, by - 18)]
        d.polygon(bolt, fill=(255, 230, 0, 255), outline=(0, 0, 0, 255), width=2)
    font = _font(41 if len(text) <= 2 else 30)
    w = d.textlength(text, font=font)
    x = 20 + max(0, (44 - w) / 2)
    d.text((x - 1, 4), text, font=font, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return img


# -------------------------------------------------------------------------- app
class App:
    def __init__(self):
        self.tracker = Tracker()
        self.offline_since = None
        self.low_warned = False
        self.full_warned = False
        self.stopping = False
        self.wake = threading.Event()
        self.icon = pystray.Icon(
            "BateriaWidget",
            make_icon(None, False),
            "Mouse M711-PRO: procurando…",
            menu=pystray.Menu(
                pystray.MenuItem(lambda _: self.icon.title, None, enabled=False),
                pystray.MenuItem("Atualizar agora", lambda: self.wake.set()),
                pystray.MenuItem("Iniciar com o Windows", self.toggle_startup, checked=lambda _: os.path.exists(STARTUP_VBS)),
                pystray.MenuItem("Sair", self.quit),
            ),
        )

    def toggle_startup(self):
        if os.path.exists(STARTUP_VBS):
            os.remove(STARTUP_VBS)
            return
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        with open(STARTUP_VBS, "w", encoding="utf-8") as f:
            f.write(f'CreateObject("WScript.Shell").Run """{pyw}"" ""{os.path.abspath(__file__)}""", 0\n')

    def quit(self):
        self.stopping = True
        self.wake.set()
        self.icon.stop()

    def refresh(self):
        r = read_redragon_m711()
        t = self.tracker
        if r is None:
            self.offline_since = self.offline_since or time.time()
            last = f" (último: {t.pct}%)" if t.pct is not None else ""
            self.icon.icon = make_icon(None, False)
            self.icon.title = f"Mouse M711-PRO: sem resposta — desligado ou dormindo{last}"
            return
        self.offline_since = None
        pct, charging = r
        t.update(pct, charging)
        est = t.estimate_minutes()
        if charging:
            if pct >= 100:
                extra = "carga completa"
            else:
                extra = f"cheio em ~{fmt_minutes(est)}" if est else "carregando — calculando previsão…"
        else:
            extra = f"dura ~{fmt_minutes(est)}" if est else "calculando autonomia…"
        self.icon.icon = make_icon(pct, charging)
        self.icon.title = f"Mouse M711-PRO: {pct}%{' ⚡' if charging else ''} — {extra}"[:127]

        # avisos
        if not charging and pct <= LOW_PCT and not self.low_warned:
            self.low_warned = True
            self.icon.notify(f"Bateria do mouse em {pct}%. Hora de carregar.", "Bateria baixa")
        if charging or pct > LOW_PCT:
            self.low_warned = False
        if charging and pct >= 100 and not self.full_warned:
            self.full_warned = True
            self.icon.notify("O mouse terminou de carregar.", "Carga completa")
        if not charging:
            self.full_warned = False

    def loop(self, icon):
        icon.visible = True
        while not self.stopping:
            try:
                self.refresh()
            except Exception as e:  # nunca derrubar o widget
                self.icon.title = f"Mouse M711-PRO: erro — {e}"[:127]
            self.wake.wait(POLL_SECONDS)
            self.wake.clear()

    def run(self):
        self.icon.run(setup=lambda icon: threading.Thread(target=self.loop, args=(icon,), daemon=True).start())


if __name__ == "__main__":
    if "--teste" in sys.argv:
        print(read_redragon_m711())
    else:
        App().run()
