"""Widget de bateria na bandeja do Windows — um ícone por aparelho.

Mouse Redragon M711-PRO (receptor 25A7:FA07 / cabo 25A7:FA08) — consulta a cada minuto:
  pedido  (feature report, coleção usage_page 0xFF02): 08 04 00.. checksum
  resposta (input report, coleção usage_page 0xFF01):  09 04 00 00 00 02 NIVEL CARREGANDO .. checksum
  NIVEL vai de 0 a 10 (x10 = %); checksum = (0x55 - soma dos 16 bytes) & 0xFF

Fone MCHOSE V9 Pro (receptor 291D:385D) — o fone avisa sozinho, o widget só escuta:
  input report na coleção usage_page 0xFF90:
    55 65 PCT 02   -> ligado, bateria PCT %
    55 65 00 1A    -> fone desligado / fora de alcance
    55 11 02       -> fone conectou ao receptor
  Mensagens não reconhecidas vão para eventos_fone.log (para descobrir o status de carga).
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
EVENT_LOG = os.path.join(APP_DIR, "eventos_fone.log")
STARTUP_VBS = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup\BateriaWidget.vbs")
POLL_SECONDS = 60
LOW_PCT = 20


# ------------------------------------------------------------------ mouse (HID)
def _mouse_packet(cmd):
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
            if tx.send_feature_report(_mouse_packet(0x04)) < 0:
                continue
            deadline = time.time() + 1.5
            while time.time() < deadline:
                r = rx.read(64)
                if r and len(r) >= 8 and r[0] == 0x09 and r[1] == 0x04:
                    return min(r[6], 10) * 10, bool(r[7])
                time.sleep(0.02)
        except OSError:
            pass
        finally:
            rx.close()
            tx.close()
    return None


# -------------------------------------------------------------- estado / previsão
_state_lock = threading.Lock()


def _load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


_STATE = _load_state()


def _save_state():
    with _state_lock:
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(_STATE, f, indent=1)
        except OSError:
            pass


class Tracker:
    """Aprende quantos minutos o aparelho leva por 1% (carga e descarga) e faz a previsão."""

    def __init__(self, key):
        self.s = _STATE.setdefault(key, {})
        self.s.setdefault("charge_min_per_pct", None)
        self.s.setdefault("discharge_min_per_pct", None)
        self.pct = None
        self.charging = None
        self.last_change = None
        self.change_valid = False

    def _learn(self, key, minutes):
        old = self.s.get(key)
        self.s[key] = round(minutes if old is None else 0.6 * old + 0.4 * minutes, 2)

    def update(self, pct, charging):
        now = time.time()
        if self.pct is None or charging != self.charging:
            self.last_change, self.change_valid = now, False
        elif pct != self.pct:
            delta = pct - self.pct
            if self.change_valid and abs(delta) <= 10:
                per_pct = (now - self.last_change) / 60 / abs(delta)
                if charging and delta > 0:
                    self._learn("charge_min_per_pct", per_pct)
                elif not charging and delta < 0:
                    self._learn("discharge_min_per_pct", per_pct)
            self.last_change, self.change_valid = now, True
        self.pct, self.charging = pct, charging
        self.s["last_pct"], self.s["last_seen"] = pct, now
        _save_state()

    def estimate_minutes(self):
        if self.pct is None:
            return None
        if self.charging:
            rate, left = self.s["charge_min_per_pct"], 100 - self.pct
        else:
            rate, left = self.s["discharge_min_per_pct"], self.pct
        if rate is None or left <= 0:
            return None
        spent = (time.time() - self.last_change) / 60 if self.change_valid else 0
        return max(left * rate - spent, 1)


def fmt_minutes(m):
    m = int(round(m))
    if m < 60:
        return f"{m} min"
    h, mm = divmod(m, 60)
    if h >= 48:
        return f"{h // 24} dias"
    return f"{h}h{mm:02d}"


# ------------------------------------------------------------- desenho (estilo iOS)
GREEN, YELLOW, RED = (52, 199, 89, 255), (255, 204, 0, 255), (255, 69, 58, 255)
TRACK, WHITE, GREY = (64, 64, 68, 255), (255, 255, 255, 255), (142, 142, 147, 255)
PANEL_BG = (28, 28, 30, 255)


def _font(size, bold=False):
    names = ("segoeuisb.ttf", "segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")
    for name in names:
        try:
            return ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name), size)
        except OSError:
            continue
    return ImageFont.load_default()


def level_color(pct):
    if pct is None:
        return GREY
    return RED if pct <= LOW_PCT else YELLOW if pct <= 40 else GREEN


def _draw_glyph(d, kind, cx, cy, s, color, w):
    """Símbolo de contorno (tipo SF Symbols) com altura ~s, centrado em (cx, cy)."""
    if kind == "fone":
        r = s * 0.46
        top = cy - s * 0.42
        d.arc((cx - r, top, cx + r, top + 2 * r), 180, 360, fill=color, width=w)
        d.line((cx - r + w / 2, top + r, cx - r + w / 2, cy + s * 0.18), fill=color, width=w)
        d.line((cx + r - w / 2, top + r, cx + r - w / 2, cy + s * 0.18), fill=color, width=w)
        cw, ch = s * 0.26, s * 0.42
        for x0 in (cx - r - w * 0.2, cx + r - cw + w * 0.2):
            d.rounded_rectangle((x0, cy + s * 0.08, x0 + cw, cy + s * 0.08 + ch), radius=cw * 0.35, fill=color)
    else:  # mouse
        bw, bh = s * 0.62, s
        x0, y0 = cx - bw / 2, cy - bh / 2
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=bw / 2, outline=color, width=w)
        d.line((cx, y0 + w, cx, y0 + bh * 0.36), fill=color, width=w)
        d.line((x0 + w, y0 + bh * 0.36, x0 + bw - w, y0 + bh * 0.36), fill=color, width=w)


def _bolt(d, cx, cy, h, fill, outline=None, ow=0):
    k = h / 10
    pts = [(cx + 1.2 * k, cy - 5 * k), (cx - 3.2 * k, cy + 0.8 * k), (cx - 0.2 * k, cy + 0.8 * k),
           (cx - 1.2 * k, cy + 5 * k), (cx + 3.2 * k, cy - 0.8 * k), (cx + 0.2 * k, cy - 0.8 * k)]
    d.polygon(pts, fill=fill, outline=outline, width=ow)


def render_ring(pct, charging, kind, size, stroke=0.11, gap_color=None, glyph=0.40, disk=None):
    """Anel de bateria com o símbolo do aparelho no meio. Desenha em 4x e reduz (antialias)."""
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
        # pontas arredondadas
        import math
        R = (box[2] - box[0]) / 2 - sw / 2
        c = S / 2
        for ang in (start, end):
            a = math.radians(ang)
            x, y = c + R * math.cos(a), c + R * math.sin(a)
            d.ellipse((x - sw / 2, y - sw / 2, x + sw / 2, y + sw / 2), fill=color)
    _draw_glyph(d, kind, S / 2, S / 2, S * glyph, WHITE if pct is not None else GREY, max(3, int(S * 0.045 * glyph / 0.40)))
    if charging:
        bh = sw * 2.2
        if gap_color is not None:  # abre um vão no anel, como no iOS
            d.ellipse((S / 2 - bh * 0.45, sw / 2 - bh * 0.55, S / 2 + bh * 0.45, sw / 2 + bh * 0.55), fill=gap_color)
            _bolt(d, S / 2, sw / 2, bh, fill=color)
        else:
            _bolt(d, S / 2, sw / 2 + 1, bh, fill=color, outline=(0, 0, 0, 255), ow=max(2, S // 64))
    return img.resize((size, size), Image.LANCZOS)


def make_icon(pct, charging, kind="mouse"):
    """Ícone da bandeja: só o anel com o símbolo (a % aparece ao passar o mouse e no painel)."""
    return render_ring(pct, charging, kind, 64, stroke=0.17, glyph=0.50, disk=PANEL_BG, gap_color=PANEL_BG)


def render_panel(devices, scale=1.0):
    """Painel no estilo do widget 'Baterias' do iPhone."""
    ring, cell, pad = int(92 * scale), int(118 * scale), int(22 * scale)
    W = pad * 2 + cell * len(devices)
    H = pad + ring + int(56 * scale)
    S = 3  # supersampling do fundo/texto
    img = Image.new("RGBA", (W * S, H * S), (1, 1, 1, 255))  # (1,1,1) = cor transparente da janela
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W * S - 1, H * S - 1), radius=int(26 * scale * S), fill=PANEL_BG)
    font = _font(int(25 * scale * S))
    for i, dev in enumerate(devices):
        cx = (pad + cell * i + cell / 2) * S
        pct = dev.pct if dev.online else dev.tracker.s.get("last_pct")
        txt = f"{pct}%" if pct is not None else "—"
        w = d.textlength(txt, font=font)
        d.text((cx - w / 2, (pad + ring + 10 * scale) * S), txt, font=font, fill=WHITE if dev.online else GREY)
    img = img.resize((W, H), Image.LANCZOS)
    for i, dev in enumerate(devices):
        r = render_ring(dev.pct if dev.online else None, dev.charging and dev.online, dev.kind, ring, gap_color=PANEL_BG)
        img.alpha_composite(r, (int(pad + cell * i + (cell - ring) / 2), pad))
    # cantos: tudo que não for opaco vira a cor-chave transparente
    bg = Image.new("RGBA", img.size, (1, 1, 1, 255))
    bg.alpha_composite(img)
    return bg.convert("RGB")


# ------------------------------------------------------------------- aparelhos
class Device:
    """Um aparelho = um ícone na bandeja + uma coluna no painel."""

    def __init__(self, key, name, kind):
        self.name, self.kind = name, kind
        self.tracker = Tracker(key)
        self.pct, self.charging, self.online = None, False, False
        self.low_warned = self.full_warned = False
        self.icon = pystray.Icon(f"BateriaWidget-{key}", make_icon(None, False, kind), f"{name}: procurando…")

    def show(self, pct, charging):
        t = self.tracker
        t.update(pct, charging)
        self.pct, self.charging, self.online = pct, charging, True
        est = t.estimate_minutes()
        if charging:
            extra = "carga completa" if pct >= 100 else (f"cheio em ~{fmt_minutes(est)}" if est else "carregando — calculando previsão…")
        else:
            extra = f"dura ~{fmt_minutes(est)}" if est else "calculando autonomia…"
        self.icon.icon = make_icon(pct, charging, self.kind)
        self.icon.title = f"{self.name}: {pct}%{' ⚡' if charging else ''} — {extra}"[:127]
        if not charging and pct <= LOW_PCT and not self.low_warned:
            self.low_warned = True
            self.icon.notify(f"{self.name} com {pct}% de bateria. Hora de carregar.", "Bateria baixa")
        if charging or pct > LOW_PCT:
            self.low_warned = False
        if charging and pct >= 100 and not self.full_warned:
            self.full_warned = True
            self.icon.notify(f"{self.name} terminou de carregar.", "Carga completa")
        if not charging:
            self.full_warned = False

    def show_stale(self):
        """Mostra o último valor salvo (o fone só manda a bateria quando conecta/muda)."""
        last, when = self.tracker.s.get("last_pct"), self.tracker.s.get("last_seen")
        if last is None or not when:
            return False
        self.pct, self.charging, self.online = last, False, True
        self.icon.icon = make_icon(last, False, self.kind)
        self.icon.title = f"{self.name}: {last}% (última leitura {time.strftime('%d/%m %H:%M', time.localtime(when))})"
        return True

    def show_offline(self, why):
        last = self.tracker.s.get("last_pct")
        when = self.tracker.s.get("last_seen")
        info = f" (último: {last}% às {time.strftime('%d/%m %H:%M', time.localtime(when))})" if last is not None and when else ""
        self.tracker.pct = None  # próxima leitura recomeça a contagem da previsão
        self.online = False
        self.icon.icon = make_icon(None, False, self.kind)
        self.icon.title = f"{self.name}: {why}{info}"[:127]


def mouse_loop(dev, app):
    while not app.stopping.is_set():
        try:
            r = read_redragon_m711()
            if r is None:
                dev.show_offline("sem resposta — desligado ou dormindo")
            else:
                dev.show(*r)
        except Exception as e:  # nunca derrubar o widget
            dev.icon.title = f"{dev.name}: erro — {e}"[:127]
        app.wake.wait(POLL_SECONDS)
        app.wake.clear()


def _log_event(data):
    try:
        with open(EVENT_LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {data.hex(' ')}\n")
    except OSError:
        pass


def headset_loop(dev, app):
    """O fone só manda a bateria quando conecta ou quando algo muda: fica escutando."""
    if not dev.show_stale():
        dev.show_offline("aguardando o fone (desligue e ligue o fone para ler)")
    while not app.stopping.is_set():
        path = next((d["path"] for d in hid.enumerate(0x291D, 0x385D) if d["usage_page"] == 0xFF90), None)
        if path is None:
            dev.show_offline("receptor não conectado")
            app.stopping.wait(10)
            continue
        h = hid.device()
        try:
            h.open_path(path)
            while not app.stopping.is_set():
                r = h.read(65, 1000)
                if not r:
                    continue
                data = bytes(r[:8])
                _log_event(data)  # diagnóstico: registra tudo que o fone manda
                if data[0] == 0x55 and data[1] == 0x65:
                    pct, status = data[2], data[3]
                    if status == 0x1A:
                        dev.show_offline("fone desligado ou fora de alcance")
                    else:
                        dev.show(min(pct, 100), False)  # status de carga ainda não mapeado
                elif data[0] == 0x55 and data[1] == 0x11:
                    pass  # fone conectou; a bateria chega na mensagem seguinte
        except OSError:
            app.stopping.wait(5)  # receptor removido: tenta de novo
        except Exception as e:  # nunca deixar a escuta morrer
            _log_event(f"ERRO {e!r}".encode())
            app.stopping.wait(5)
        finally:
            h.close()


# -------------------------------------------------------------------------- app
class App:
    def __init__(self):
        self.stopping = threading.Event()
        self.wake = threading.Event()
        self.panel_cfg = _STATE.setdefault("painel", {"visivel": True, "topo": True, "x": None, "y": None})
        self.devices = [
            (Device("mouse", "Mouse M711-PRO", "mouse"), mouse_loop),
            (Device("fone", "Fone V9 Pro", "fone"), headset_loop),
        ]
        menu = pystray.Menu(
            pystray.MenuItem("Mostrar painel", self.toggle_panel, checked=lambda _: self.panel_cfg["visivel"]),
            pystray.MenuItem("Painel sempre por cima", self.toggle_top, checked=lambda _: self.panel_cfg["topo"]),
            pystray.MenuItem("Atualizar agora", lambda: self.wake.set()),
            pystray.MenuItem("Iniciar com o Windows", self.toggle_startup, checked=lambda _: os.path.exists(STARTUP_VBS)),
            pystray.MenuItem("Sair", self.quit),
        )
        for dev, _ in self.devices:
            dev.icon.menu = menu

    # --- menu
    def toggle_panel(self):
        self.panel_cfg["visivel"] = not self.panel_cfg["visivel"]
        _save_state()

    def toggle_top(self):
        self.panel_cfg["topo"] = not self.panel_cfg["topo"]
        _save_state()

    def toggle_startup(self):
        if os.path.exists(STARTUP_VBS):
            os.remove(STARTUP_VBS)
            return
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        with open(STARTUP_VBS, "w", encoding="utf-8") as f:
            f.write(f'CreateObject("WScript.Shell").Run """{pyw}"" ""{os.path.abspath(__file__)}""", 0\n')

    def quit(self):
        self.stopping.set()
        self.wake.set()

    # --- painel (tkinter roda na thread principal)
    def _panel(self):
        import tkinter as tk
        from PIL import ImageTk
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        root = tk.Tk()
        root.overrideredirect(True)
        root.configure(bg="#010101")
        root.wm_attributes("-transparentcolor", "#010101")
        scale = root.winfo_fpixels("1i") / 96
        label = tk.Label(root, bd=0, bg="#010101")
        label.pack()
        devs = [d for d, _ in self.devices]
        state = {"key": None, "img": None, "drag": None, "shown": None, "top": None}

        def place_default(w, h):
            if self.panel_cfg.get("x") is None:
                sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
                self.panel_cfg["x"], self.panel_cfg["y"] = sw - w - int(24 * scale), sh - h - int(72 * scale)
            root.geometry(f"+{self.panel_cfg['x']}+{self.panel_cfg['y']}")

        def tick():
            if self.stopping.is_set():
                root.destroy()
                return
            key = tuple((d.pct, d.charging, d.online) for d in devs)
            if key != state["key"]:
                state["key"] = key
                im = render_panel(devs, scale)
                state["img"] = ImageTk.PhotoImage(im)
                label.configure(image=state["img"])
                if state["shown"] is None:
                    place_default(*im.size)
            if self.panel_cfg["visivel"] != state["shown"]:
                state["shown"] = self.panel_cfg["visivel"]
                root.deiconify() if state["shown"] else root.withdraw()
            if self.panel_cfg["topo"] != state["top"]:
                state["top"] = self.panel_cfg["topo"]
                root.wm_attributes("-topmost", state["top"])
            root.after(500, tick)

        def press(e):
            state["drag"] = (e.x_root - root.winfo_x(), e.y_root - root.winfo_y())

        def move(e):
            dx, dy = state["drag"]
            root.geometry(f"+{e.x_root - dx}+{e.y_root - dy}")

        def release(_):
            self.panel_cfg["x"], self.panel_cfg["y"] = root.winfo_x(), root.winfo_y()
            _save_state()

        menu = tk.Menu(root, tearoff=0)
        menu.add_command(label="Esconder painel", command=self.toggle_panel)
        menu.add_command(label="Sempre por cima (liga/desliga)", command=self.toggle_top)
        menu.add_separator()
        menu.add_command(label="Sair", command=self.quit)
        label.bind("<ButtonPress-1>", press)
        label.bind("<B1-Motion>", move)
        label.bind("<ButtonRelease-1>", release)
        label.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
        tick()
        root.mainloop()

    def run(self):
        for dev, loop in self.devices:
            dev.icon.run_detached()
            dev.icon.visible = True
            threading.Thread(target=loop, args=(dev, self), daemon=True).start()
        self._panel()  # bloqueia até "Sair"
        for dev, _ in self.devices:
            dev.icon.stop()


if __name__ == "__main__":
    if "--teste" in sys.argv:
        print("mouse:", read_redragon_m711())
    else:
        App().run()
