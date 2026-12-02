"""Pop-up que aparece num canto da tela por alguns segundos, sem roubar o foco.

Roda na thread do tkinter. Outras threads só chamam alert()/summary(), que entram numa fila.
Quando escondida, a janela fica fora da tela (não fica por cima de jogos).
"""
import queue
import traceback

from . import sound, system
from .alerts import sound_kind
from .render import render_card

OFFSCREEN = -32000


class PopupManager:
    def __init__(self, root, cfg, items_for):
        """items_for(ids) -> lista de dicts para render_card (ids=None → todos os aparelhos)."""
        self.root, self.cfg, self.items_for = root, cfg, items_for
        self.scale = root.winfo_fpixels("1i") / 96
        self.q = queue.Queue()
        self.pending = {}  # id do aparelho -> Alert guardado (ex.: durante tela cheia)
        self.hide_job = self.fade_job = None
        self.opacity = 0.0

        self.win = system.popup_window(root)
        self.win.overrideredirect(True)
        system.set_screen_size(root.winfo_screenwidth(), root.winfo_screenheight())
        self.win.wm_attributes("-topmost", True)
        self.win.geometry(f"+{OFFSCREEN}+{OFFSCREEN}")
        self.win.bind("<Button-1>", lambda _e: self.hide())
        self.win.update_idletasks()
        system.make_no_activate(self.win)
        system.set_opacity(self.win, 0.0)
        root.after(250, self._tick)

    # ------------------------------------------------ chamadas de outras threads
    def alert(self, device_id, alert):
        self.q.put(("alert", device_id, alert))

    def summary(self, message=None):
        self.q.put(("summary", message))

    # ------------------------------------------------------------ thread do tk
    def _tick(self):
        try:
            self._process()
        except Exception:
            traceback.print_exc()
        finally:  # an error must never end the loop: no alert would show again until a restart
            self.root.after(250, self._tick)

    def _try_show(self, items, message, seconds):
        try:
            self._show(items, message, seconds)
        except Exception:
            traceback.print_exc()

    def _process(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if msg[0] == "alert":
                    self.pending[msg[1]] = msg[2]  # só o aviso mais recente de cada aparelho
                else:
                    self._try_show(self.items_for(None), msg[1], self.cfg["popup"]["duration"])
        except queue.Empty:
            pass
        if self.pending and not (self.cfg["popup"]["hold_while_fullscreen"] and system.is_fullscreen()):
            alerts, self.pending = self.pending, {}
            items = self.items_for(list(alerts))
            if len(items) == 1:
                message = alerts[next(iter(alerts))].text
            else:
                names = {it["id"]: it["name"] for it in items}
                message = "\n".join(f"{names[i]}: {a.text}" for i, a in alerts.items())
            critical = any(a.critical for a in alerts.values())
            self._try_show(items, message, self.cfg["popup"]["critical_duration" if critical else "duration"])
            sound.play(sound_kind(alerts.values()), self.cfg)

    def _position(self, w, h):
        left, top, right, bottom = system.work_area()
        m = int(self.cfg["popup"]["margin"] * self.scale)
        corner = self.cfg["popup"]["corner"]
        x = right - w - m if corner.endswith("right") else left + m
        y = bottom - h - m if corner.startswith("bottom") else top + m
        return x, y

    def _show(self, items, message, seconds):
        if not items:
            return
        img = render_card(items, message, self.scale)
        self.win.geometry("%dx%d" % img.size)
        self.win.update_idletasks()
        system.paint(self.win, img, self.opacity)
        x, y = self._position(*img.size)
        self._place(x, y)
        self._fade(self.opacity, 0.97)
        if self.hide_job:
            self.root.after_cancel(self.hide_job)
        self.hide_job = self.root.after(int(seconds * 1000), self.hide)

    def hide(self):
        if self.hide_job:
            self.root.after_cancel(self.hide_job)
            self.hide_job = None
        self._fade(self.opacity, 0.0, then=self._park)

    def _park(self):
        self._place(OFFSCREEN, OFFSCREEN)

    def _place(self, x, y):
        # pela geometria do Tk (senão ele reaplica a posição antiga ao redimensionar) + topo sem ativar
        self.win.geometry(f"+{x}+{y}")
        self.win.update_idletasks()
        system.move_topmost(self.win, x, y)

    def _fade(self, start, end, steps=8, then=None, i=1):
        if self.fade_job and i == 1:
            self.root.after_cancel(self.fade_job)
        a = start + (end - start) * i / steps
        self.opacity = a
        system.set_opacity(self.win, a)
        if i < steps:
            self.fade_job = self.root.after(20, self._fade, start, end, steps, then, i + 1)
        else:
            self.fade_job = None
            if then:
                then()
