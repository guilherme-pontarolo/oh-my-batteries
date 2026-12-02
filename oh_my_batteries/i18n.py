"""Translations. Add a language by copying the "en" dict, translating the values and registering it in STRINGS.

Use t("key", **kwargs). Unknown keys fall back to English, then to the key itself (so device modules may pass
plain text where no translation exists).
"""
from . import system

EN = {
    # tray menu
    "menu.show": "Show batteries",
    "menu.corner": "Alert position",
    "menu.sound": "Sounds",
    "menu.test": "Test alert",
    "menu.refresh": "Refresh now",
    "menu.settings": "Open settings",
    "menu.startup": "Start with Windows",
    "menu.startup.linux": "Start at login",
    "log.no_tray": "No system tray found: the icons may not appear. On GNOME, install the AppIndicator extension.",
    "log.no_menu": "AppIndicator for Python not found: the tray icons have no menu. Install PyGObject and the "
                   "Ayatana AppIndicator typelib.",
    "menu.quit": "Quit",
    "corner.bottom-right": "Bottom right",
    "corner.bottom-left": "Bottom left",
    "corner.top-right": "Top right",
    "corner.top-left": "Top left",
    # pop-up
    "popup.test": "This is how alerts look",
    "popup.corner": "Alerts will show up here",
    # default alert texts, from the highest level to the lowest (see config.toml)
    "alert.tier0": "Half battery left",
    "alert.tier1": "Charge when convenient",
    "alert.tier2": "Charge today",
    "alert.tier3": "Running out — charge now",
    "alert.full": "Fully charged — you can unplug it",
    # tray tooltip
    "tip.searching": "{name}: looking for device…",
    "tip.reading": "{name}: {pct}%{bolt} — {extra}",
    "tip.charged": "charged",
    "tip.full_in": "full in ~{time}",
    "tip.charging": "charging",
    "tip.lasts": "lasts ~{time}",
    "tip.estimating": "estimating battery life…",
    "tip.last": " (last: {pct}% on {when})",
    "tip.last_reading": "{name}: {pct}% (last reading {when})",
    "tip.error": "{name}: error — {error}",
    "tip.reconnecting": "{name}: reconnecting — {error}",
    "fmt.date": "%m/%d %H:%M",
    "time.min": "{m} min",
    "time.hm": "{h}h{m:02d}",
    "time.days": "{d} days",
    # offline reasons
    "offline.no_response": "no response — off or asleep",
    "offline.waiting": "waiting for the device to report its battery (turn it off and on to read)",
    "offline.receiver": "receiver not connected",
    "offline.off": "off, out of range or charging away from the PC",
    # --test
    "test.listens": "(reports by itself — run the app to listen)",
}

PT = {
    "menu.show": "Mostrar baterias",
    "menu.corner": "Posição do aviso",
    "menu.sound": "Sons",
    "menu.test": "Testar aviso",
    "menu.refresh": "Atualizar agora",
    "menu.settings": "Abrir configurações",
    "menu.startup": "Iniciar com o Windows",
    "menu.startup.linux": "Iniciar com a sessão",
    "log.no_tray": "Bandeja do sistema não encontrada: os ícones podem não aparecer. No GNOME, instale a extensão "
                   "AppIndicator.",
    "log.no_menu": "AppIndicator para Python não encontrado: os ícones da bandeja ficam sem menu. Instale o PyGObject "
                   "e o typelib do Ayatana AppIndicator.",
    "menu.quit": "Sair",
    "corner.bottom-right": "Inferior direito",
    "corner.bottom-left": "Inferior esquerdo",
    "corner.top-right": "Superior direito",
    "corner.top-left": "Superior esquerdo",
    "popup.test": "Assim aparecem os avisos",
    "popup.corner": "Os avisos vão aparecer aqui",
    "alert.tier0": "Metade da bateria",
    "alert.tier1": "Carregue quando for conveniente",
    "alert.tier2": "Carregue hoje",
    "alert.tier3": "Vai acabar — carregue agora",
    "alert.full": "Carregado — pode tirar do cabo",
    "tip.searching": "{name}: procurando…",
    "tip.reading": "{name}: {pct}%{bolt} — {extra}",
    "tip.charged": "carregado",
    "tip.full_in": "cheio em ~{time}",
    "tip.charging": "carregando",
    "tip.lasts": "dura ~{time}",
    "tip.estimating": "calculando autonomia…",
    "tip.last": " (último: {pct}% em {when})",
    "tip.last_reading": "{name}: {pct}% (última leitura {when})",
    "tip.error": "{name}: erro — {error}",
    "tip.reconnecting": "{name}: reconectando — {error}",
    "fmt.date": "%d/%m %H:%M",
    "time.min": "{m} min",
    "time.hm": "{h}h{m:02d}",
    "time.days": "{d} dias",
    "offline.no_response": "sem resposta — desligado ou dormindo",
    "offline.waiting": "aguardando o aparelho avisar a bateria (desligue e ligue para ler)",
    "offline.receiver": "receptor não conectado",
    "offline.off": "desligado, fora de alcance ou carregando fora do PC",
    "test.listens": "(avisa sozinho — rode o app para ouvir)",
}

STRINGS = {"en": EN, "pt": PT}
_lang = "en"


def detect():
    """System UI language → one of STRINGS (Portuguese for any pt-* locale, English otherwise)."""
    return system.ui_language()


def set_language(code="auto"):
    global _lang
    code = (code or "auto").lower()
    if code == "auto":
        code = detect()
    code = code.split("-")[0]
    _lang = code if code in STRINGS else "en"
    return _lang


def t(key, **kwargs):
    text = STRINGS[_lang].get(key) or EN.get(key) or key
    return text.format(**kwargs) if kwargs else text
