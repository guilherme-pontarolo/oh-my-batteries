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


# ------------------------------------------------------------------------ ícone
def _font(size):
    for name in ("segoeuib.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name), size)
        except OSError:
            continue
    return ImageFont.load_default()


def _glyph_layer(kind, color):
    """Símbolo do aparelho ocupando o ícone inteiro (vira o fundo semitransparente)."""
    layer = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if kind == "fone":
        d.arc((6, 2, 58, 58), 180, 360, fill=color, width=8)           # arco da cabeça
        d.rectangle((6, 30, 13, 40), fill=color)                       # hastes
        d.rectangle((51, 30, 58, 40), fill=color)
        d.rounded_rectangle((0, 34, 20, 63), radius=7, fill=color)     # conchas
        d.rounded_rectangle((44, 34, 64, 63), radius=7, fill=color)
    else:  # mouse
        d.rounded_rectangle((12, 0, 52, 63), radius=20, fill=color)
        cut = (0, 0, 0, 0)
        d.line((32, 0, 32, 24), fill=cut, width=3)                    # divisão dos botões
        d.line((12, 24, 52, 24), fill=cut, width=3)
        d.rounded_rectangle((29, 8, 35, 18), radius=3, fill=cut)        # rodinha
    return layer


def make_icon(pct, charging, kind="mouse"):
    if pct is None:
        color, text = (150, 150, 150, 255), "?"
    else:
        color = (230, 70, 70, 255) if pct <= LOW_PCT else (240, 190, 50, 255) if pct <= 40 else (80, 200, 100, 255)
        text = "F" if pct >= 100 else str(pct)
    # fundo: símbolo do aparelho com opacidade reduzida
    bg = _glyph_layer(kind, color)
    bg.putalpha(bg.getchannel("A").point(lambda a: a * 60 // 100))
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    img.alpha_composite(bg)
    d = ImageDraw.Draw(img)
    # percentual na frente
    font = _font(40 if len(text) <= 2 else 30)
    w = d.textlength(text, font=font)
    d.text(((64 - w) / 2, 0), text, font=font, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    # barra de bateria na frente, embaixo
    d.rounded_rectangle((1, 50, 62, 63), radius=4, fill=(0, 0, 0, 255))
    if pct:
        d.rounded_rectangle((4, 53, 4 + max(4, int(55 * pct / 100)), 60), radius=2, fill=color)
    if charging:  # raio no canto, sobre a barra
        bolt = [(50, 36), (42, 51), (48, 51), (44, 64), (58, 46), (51, 46), (56, 36)]
        d.polygon(bolt, fill=(255, 230, 0, 255), outline=(0, 0, 0, 255), width=2)
    return img


# ------------------------------------------------------------------- aparelhos
class Device:
    """Um aparelho = um ícone na bandeja."""

    def __init__(self, key, name, kind):
        self.name, self.kind = name, kind
        self.tracker = Tracker(key)
        self.low_warned = self.full_warned = False
        self.icon = pystray.Icon(f"BateriaWidget-{key}", make_icon(None, False, kind), f"{name}: procurando…")

    def show(self, pct, charging):
        t = self.tracker
        t.update(pct, charging)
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

    def show_offline(self, why):
        last = self.tracker.s.get("last_pct")
        when = self.tracker.s.get("last_seen")
        info = f" (último: {last}% às {time.strftime('%d/%m %H:%M', time.localtime(when))})" if last is not None and when else ""
        self.tracker.pct = None  # próxima leitura recomeça a contagem da previsão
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
    last, when = dev.tracker.s.get("last_pct"), dev.tracker.s.get("last_seen")
    if last is not None and when:
        # mostra o último valor conhecido até o fone mandar um novo
        dev.icon.icon = make_icon(last, False, dev.kind)
        dev.icon.title = f"{dev.name}: {last}% (última leitura {time.strftime('%d/%m %H:%M', time.localtime(when))})"
    else:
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
        self.devices = [
            (Device("mouse", "Mouse M711-PRO", "mouse"), mouse_loop),
            (Device("fone", "Fone V9 Pro", "fone"), headset_loop),
        ]
        menu = pystray.Menu(
            pystray.MenuItem("Atualizar agora", lambda: self.wake.set()),
            pystray.MenuItem("Iniciar com o Windows", self.toggle_startup, checked=lambda _: os.path.exists(STARTUP_VBS)),
            pystray.MenuItem("Sair", self.quit),
        )
        for dev, _ in self.devices:
            dev.icon.menu = menu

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

    def run(self):
        for dev, loop in self.devices:
            dev.icon.run_detached()
            dev.icon.visible = True
            threading.Thread(target=loop, args=(dev, self), daemon=True).start()
        self.stopping.wait()
        for dev, _ in self.devices:
            dev.icon.stop()


if __name__ == "__main__":
    if "--teste" in sys.argv:
        print("mouse:", read_redragon_m711())
    else:
        App().run()
