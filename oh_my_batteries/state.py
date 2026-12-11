"""state.json: última leitura, avisos já disparados e velocidade de carga/descarga aprendida, por aparelho."""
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


RATE_METHOD = 2  # rates saved without a matching "rate_method" were learned counting jitter as change: dropped


class Tracker:
    """Aprende quantos minutos o aparelho leva por 1% (carga e descarga) e faz a previsão.

    Readings jitter: a device reporting in 10% steps can flip 60, 50, 60, 50... for hours. So only a new low
    (discharging) or a new high (charging) counts as change; going back up to one step is ignored. The time per
    1% is measured from the moment the previous mark was reached, which is only known after a change was seen.
    """

    def __init__(self, store, step=1):
        self.s = store
        if self.s.get("rate_method") != RATE_METHOD:
            self.s["charge_min_per_pct"] = self.s["discharge_min_per_pct"] = None
            self.s["rate_method"] = RATE_METHOD
        self.step = step
        self.pct = None
        self.charging = None
        self.mark = None          # lowest level seen while discharging, highest while charging
        self.mark_since = None    # when `mark` was reached
        self.mark_valid = False   # True when that moment was seen (not just the first reading)

    def _learn(self, key, minutes):
        old = self.s.get(key)
        self.s[key] = round(minutes if old is None else 0.6 * old + 0.4 * minutes, 2)

    def update(self, pct, charging):
        now = time.time()
        moved = 0 if self.pct is None else (pct - self.mark if charging else self.mark - pct)
        if self.pct is None or charging != self.charging or moved < -self.step:
            # first reading, charger plugged/unplugged, or a jump the wrong way (charged where we can't see it)
            self.mark, self.mark_since, self.mark_valid = pct, now, False
        elif moved > 0:
            if self.mark_valid and moved <= 10:
                key = "charge_min_per_pct" if charging else "discharge_min_per_pct"
                self._learn(key, (now - self.mark_since) / 60 / moved)
            self.mark, self.mark_since, self.mark_valid = pct, now, True
        self.pct, self.charging = pct, charging
        self.s["last_pct"], self.s["last_seen"] = pct, now

    def reset(self):
        self.pct = None

    def estimate_minutes(self):
        if self.pct is None:
            return None
        if self.charging:
            rate, left = self.s["charge_min_per_pct"], 100 - self.mark
        else:
            rate, left = self.s["discharge_min_per_pct"], self.mark
        if rate is None or left <= 0:
            return None
        spent = (time.time() - self.mark_since) / 60 if self.mark_valid else 0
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
