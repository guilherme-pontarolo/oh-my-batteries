"""estado.json: última leitura, avisos já disparados e velocidade de carga/descarga aprendida, por aparelho."""
import json
import os
import threading
import time

from . import paths
_lock = threading.Lock()
_LEGACY_KEYS = {"mouse": "redragon_m711", "fone": "mchose_v9pro"}  # versões antigas usavam esses nomes


def _load():
    try:
        with open(paths.state_file(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    for old, new in _LEGACY_KEYS.items():
        if old in data and new not in data:
            data[new] = data.pop(old)
    data.pop("painel", None)
    return data


_STATE = None  # loaded on first use, after app.main() migrated legacy files


def section(key):
    global _STATE
    with _lock:
        if _STATE is None:
            _STATE = _load()
        return _STATE.setdefault(key, {})


def save():
    with _lock:
        if _STATE is None:
            return
        try:
            tmp = paths.state_file() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(_STATE, f, indent=1)
            os.replace(tmp, paths.state_file())
        except OSError:
            pass


class Tracker:
    """Aprende quantos minutos o aparelho leva por 1% (carga e descarga) e faz a previsão."""

    def __init__(self, store):
        self.s = store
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

    def reset(self):
        self.pct = None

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
    from .i18n import t
    m = int(round(m))
    if m < 60:
        return t("time.min", m=m)
    h, mm = divmod(m, 60)
    if h >= 48:
        return t("time.days", d=h // 24)
    return t("time.hm", h=h, m=mm)
