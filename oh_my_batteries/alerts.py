"""Decide quando avisar. Lógica pura (sem Windows/HID) — coberta por tests/test_alerts.py."""
import math
from dataclasses import dataclass

HYSTERESIS = 5  # an alerted level counts again once the battery rises this much above it, plus one device step
# (devices that report in 10% steps flip back and forth one step for hours near a boundary: 60, 50, 60, 50...)


@dataclass(frozen=True)
class Alert:
    level: int
    text: str
    critical: bool = False
    charged: bool = False  # "finished charging" alert


def sound_kind(alerts):
    """Which sound to play for alerts shown together: "critical" > "low" > "charged" (None if empty)."""
    alerts = list(alerts)
    if not alerts:
        return None
    if any(a.critical for a in alerts):
        return "critical"
    return "charged" if all(a.charged for a in alerts) else "low"


def effective_levels(alert_cfg, step, default_text=lambda tier: ""):
    """Arredonda os níveis para cima no degrau do aparelho (step=10: 15→20, 5→10).
    Se dois caem no mesmo valor, fica o mais crítico (o de nível original menor).
    Itens sem "text" usam default_text(tier), onde tier 0 é o nível mais alto da lista."""
    out = {}
    ordered = sorted(alert_cfg, key=lambda a: a["level"], reverse=True)
    for tier, a in enumerate(ordered):
        lvl = int(math.ceil(a["level"] / step) * step) if step > 1 else int(a["level"])
        text = a.get("text") or default_text(min(tier, 3))
        out[lvl] = Alert(lvl, text, bool(a.get("critical", False)))
    return sorted(out.values(), key=lambda a: a.level, reverse=True)


class AlertState:
    """Estado dos avisos de um aparelho. `store` é um dict persistido (state.json)."""

    def __init__(self, alerts, full_text, store, step=1):
        self.alerts = alerts
        self.rearm = step + HYSTERESIS
        self.full_text = full_text
        self.store = store
        self.store.setdefault("avisados", [])
        self.store.setdefault("cheio_avisado", False)

    def check(self, pct, charging):
        """Chame a cada leitura. Retorna o Alert a mostrar agora, ou None."""
        fired = set(self.store["avisados"])
        for lvl in list(fired):
            if pct >= lvl + self.rearm:
                fired.discard(lvl)
        result = None
        if charging:
            if pct >= 100 and self.full_text and not self.store["cheio_avisado"]:
                self.store["cheio_avisado"] = True
                result = Alert(100, self.full_text, charged=True)
        else:
            self.store["cheio_avisado"] = False
            crossed = [a for a in self.alerts if pct <= a.level and a.level not in fired]
            if crossed:
                fired.update(a.level for a in crossed)
                result = min(crossed, key=lambda a: a.level)  # pulou vários níveis: mostra só o mais baixo
        self.store["avisados"] = sorted(fired, reverse=True)
        return result
