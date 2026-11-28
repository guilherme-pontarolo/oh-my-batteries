"""Decide quando avisar. Lógica pura (sem Windows/HID) — coberta por tests/test_alerts.py."""
import math
from dataclasses import dataclass

HYSTERESIS = 5  # um nível já avisado volta a valer quando a bateria sobe 5 pontos acima dele


@dataclass(frozen=True)
class Alert:
    level: int
    text: str
    critical: bool = False


def effective_levels(alert_cfg, step):
    """Arredonda os níveis para cima no degrau do aparelho (step=10: 15→20, 5→10).
    Se dois caem no mesmo valor, fica o mais crítico (o de nível original menor)."""
    out = {}
    for a in sorted(alert_cfg, key=lambda a: a["nivel"], reverse=True):
        lvl = int(math.ceil(a["nivel"] / step) * step) if step > 1 else int(a["nivel"])
        out[lvl] = Alert(lvl, a.get("texto", ""), bool(a.get("critico", False)))
    return sorted(out.values(), key=lambda a: a.level, reverse=True)


class AlertState:
    """Estado dos avisos de um aparelho. `store` é um dict persistido (estado.json)."""

    def __init__(self, alerts, full_text, store):
        self.alerts = alerts
        self.full_text = full_text
        self.store = store
        self.store.setdefault("avisados", [])
        self.store.setdefault("cheio_avisado", False)

    def check(self, pct, charging):
        """Chame a cada leitura. Retorna o Alert a mostrar agora, ou None."""
        fired = set(self.store["avisados"])
        for lvl in list(fired):
            if pct >= lvl + HYSTERESIS:
                fired.discard(lvl)
        result = None
        if charging:
            if pct >= 100 and self.full_text and not self.store["cheio_avisado"]:
                self.store["cheio_avisado"] = True
                result = Alert(100, self.full_text)
        else:
            self.store["cheio_avisado"] = False
            crossed = [a for a in self.alerts if pct <= a.level and a.level not in fired]
            if crossed:
                fired.update(a.level for a in crossed)
                result = min(crossed, key=lambda a: a.level)  # pulou vários níveis: mostra só o mais baixo
        self.store["avisados"] = sorted(fired, reverse=True)
        return result
