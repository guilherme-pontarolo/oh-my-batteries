"""Liga tudo: aparelhos → leituras → ícone da bandeja + avisos no pop-up."""
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
import traceback

from . import config, paths, sound, startup, state, system
from .i18n import set_language, t
from .alerts import AlertState, effective_levels
from .devices import ALL
from .popup import PopupManager
from .render import tray_icon
from .state import Tracker, fmt_minutes

pystray = system.load_pystray()



def _when(ts):
    return time.strftime(t("fmt.date"), time.localtime(ts))


class Runtime:
    """Estado vivo de um aparelho: última leitura, previsão, avisos e ícone da bandeja."""

    def __init__(self, device, cfg, app):
        self.dev, self.app = device, app
        store = state.section(device.id)
        self.tracker = Tracker(store, device.step)
        self.alerts = AlertState(effective_levels(cfg["alert"], device.step, lambda tier: t(f"alert.tier{tier}")),
                                 t("alert.full") if cfg["alert_when_charged"] else "",
                                 store.setdefault("avisos", {}), device.step)
        self.pct, self.charging, self.online = None, False, False
        self.icon = pystray.Icon(f"bateria-{device.id}", tray_icon(None, False, device.glyph),
                                 system.tray_text(t("tip.searching", name=device.name)))

    def item(self):
        return {"id": self.dev.id, "name": self.dev.name, "glyph": self.dev.glyph,
                "pct": self.pct if self.online else self.tracker.s.get("last_pct"),
                "charging": self.charging, "online": self.online}

    def _set_title(self, title):
        title = system.tray_text(title)[:127]
        if title == self.icon.title:
            return
        self.icon.title = title
        if not system.TRAY_TOOLTIP:  # the text is a menu line there (see App._menu)
            self.icon.update_menu()

    def _set_icon(self, title):
        try:
            self.icon.icon = tray_icon(self.pct if self.online else None, self.charging and self.online, self.dev.glyph)
            self._set_title(title)
        except Exception:  # a tray problem must not stop the alerts
            traceback.print_exc()

    def on_reading(self, r):
        self.tracker.update(r.pct, r.charging)
        self.pct, self.charging, self.online = r.pct, r.charging, True
        est = self.tracker.estimate_minutes()
        if r.charging:
            extra = t("tip.charged") if r.pct >= 100 else (t("tip.full_in", time=fmt_minutes(est)) if est else t("tip.charging"))
        else:
            extra = t("tip.lasts", time=fmt_minutes(est)) if est else t("tip.estimating")
        self._set_icon(t("tip.reading", name=self.dev.name, pct=r.pct, bolt=" ⚡" if r.charging else "", extra=extra))
        alert = self.alerts.check(r.pct, r.charging)
        state.save()
        if alert:
            self.app.popup.alert(self.dev.id, alert)

    def on_offline(self, why):
        self.tracker.reset()
        self.online = False
        last, when = self.tracker.s.get("last_pct"), self.tracker.s.get("last_seen")
        info = t("tip.last", pct=last, when=_when(when)) if last is not None and when else ""
        self._set_icon(f"{self.dev.name}: {t(why)}{info}")

    def show_last_known(self):
        """Aparelhos que só avisam quando mudam: mostra o último valor salvo até chegar um novo."""
        last, when = self.tracker.s.get("last_pct"), self.tracker.s.get("last_seen")
        if last is None or not when:
            return False
        self.pct, self.charging, self.online = last, False, True
        self._set_icon(t("tip.last_reading", name=self.dev.name, pct=last, when=_when(when)))
        return True

    # --------------------------------------------------------------- threads
    def poll_loop(self):
        while not self.app.stop.is_set():
            try:
                r = self.dev.read()
                if r is None:
                    self.on_offline("offline.no_response")
                else:
                    self.on_reading(r)
            except Exception as e:  # nunca derrubar o app por um aparelho
                self._set_title(t("tip.error", name=self.dev.name, error=e))
            self.app.wake.wait(self.app.cfg["poll_interval"])
            self.app.wake.clear()

    def listen_loop(self):
        if not self.show_last_known():
            self.on_offline("offline.waiting")
        while not self.app.stop.is_set():
            try:
                self.dev.listen(self.on_reading, self.on_offline, self.app.stop)
            except Exception as e:  # receptor removido etc.: tenta de novo
                self._set_title(t("tip.reconnecting", name=self.dev.name, error=e))
                self.app.stop.wait(5)


class App:
    def __init__(self):
        self.cfg = config.load()
        self.cfg_mtime = config.mtime()
        self.restart = False
        set_language(self.cfg["language"])
        self.stop = threading.Event()
        self.wake = threading.Event()
        enabled = self.cfg.get("devices", {})
        self.runtimes = [Runtime(cls(), self.cfg, self) for cls in ALL if enabled.get(cls.id, True)]
        self.popup = None

    # --------------------------------------------------------------- menu
    def _menu(self, rt):
        corner_items = [
            pystray.MenuItem(t(f"corner.{key}"), self._set_corner(key), radio=True,
                             checked=lambda _i, k=key: self.cfg["popup"]["corner"] == k)
            for key in config.CORNERS
        ]
        status = [] if system.TRAY_TOOLTIP else [
            pystray.MenuItem(lambda _i: rt.icon.title, None, enabled=False), pystray.Menu.SEPARATOR]
        return pystray.Menu(
            *status,
            pystray.MenuItem(t("menu.show"), lambda: self.popup.summary(), default=True),
            pystray.MenuItem(t("menu.corner"), pystray.Menu(*corner_items)),
            pystray.MenuItem(t("menu.sound"), self._toggle_sound,
                             checked=lambda _i: self.cfg["sound"]["enabled"]),
            pystray.MenuItem(t("menu.test"), self._test_alert),
            pystray.MenuItem(t("menu.refresh"), lambda: self.wake.set()),
            pystray.MenuItem(t("menu.settings"), lambda: system.open_text_file(paths.config_file())),
            pystray.MenuItem(t(startup.menu_key()), self._toggle_startup, checked=lambda _i: startup.is_enabled()),
            pystray.MenuItem(t("menu.quit"), self.quit),
        )

    def _set_corner(self, key):
        def action():
            self.cfg["popup"]["corner"] = key
            config.save_corner(key)
            self.cfg_mtime = config.mtime()  # mudança nossa: não reiniciar por causa dela
            self._refresh_menus()
            self.popup.summary(t("popup.corner"))
        return action

    def _toggle_sound(self):
        enabled = not self.cfg["sound"]["enabled"]
        self.cfg["sound"]["enabled"] = enabled
        config.save_sound_enabled(enabled)
        self.cfg_mtime = config.mtime()  # our own change: don't restart because of it
        self._refresh_menus()

    def _test_alert(self):
        self.popup.summary(t("popup.test"))
        sound.play("low", self.cfg)

    def _refresh_menus(self):
        # o pystray só recalcula as marcações (✓/●) do menu quando pedimos
        for rt in self.runtimes:
            rt.icon.update_menu()

    def _toggle_startup(self):
        if startup.is_enabled():
            startup.disable()
        else:
            startup.enable()
        self._refresh_menus()

    def quit(self):
        self.stop.set()
        self.wake.set()

    def _items_for(self, ids):
        return [rt.item() for rt in self.runtimes if ids is None or rt.dev.id in ids]

    # --------------------------------------------------------------- execução
    def run(self):
        system.enable_dpi_awareness()
        self._instance = system.acquire_single_instance()
        if self._instance is None:
            return  # já existe uma cópia rodando
        startup.refresh()
        root = tk.Tk()
        root.withdraw()
        self.popup = PopupManager(root, self.cfg, self._items_for)
        for rt in self.runtimes:
            rt.icon.menu = self._menu(rt)
        system.start_tray([rt.icon for rt in self.runtimes], root)
        for rt in self.runtimes:
            loop = rt.poll_loop if rt.dev.mode == "poll" else rt.listen_loop
            threading.Thread(target=loop, daemon=True, name=rt.dev.id).start()

        pending = {"mtime": None, "since": 0.0}

        def config_changed():
            """config.toml salvo por fora → reinicia o app (aplica qualquer opção). Espera 1 s sem novas
            gravações e ignora arquivo inválido (edição pela metade)."""
            m = config.mtime()
            if m is None or m == self.cfg_mtime:
                pending["mtime"] = None
                return False
            if m != pending["mtime"]:
                pending["mtime"], pending["since"] = m, time.time()
                return False
            if time.time() - pending["since"] < 1.0:
                return False
            if not config.is_valid():
                self.cfg_mtime = m  # ignora até a próxima gravação
                return False
            return True

        def watch():
            if not self.stop.is_set() and config_changed():
                self.restart = True
                self.quit()
            if self.stop.is_set():
                root.quit()
            else:
                root.after(300, watch)

        watch()
        root.mainloop()
        for rt in self.runtimes:
            rt.icon.stop()
        state.save()
        if self.restart:
            subprocess.Popen(startup.launch_args(), cwd=paths.user_dir())
        # sai na hora: threads internas do pystray às vezes seguram o processo aberto
        os._exit(0)


def main():
    paths.prepare_user_data()
    if "--test" in sys.argv or "--teste" in sys.argv:
        set_language(config.load()["language"])
        for cls in ALL:
            dev = cls()
            print(f"{dev.name}:", dev.read() if dev.mode == "poll" else t("test.listens"))
        return
    try:
        startup.apply_installer_corner()
    except Exception:
        pass
    App().run()
