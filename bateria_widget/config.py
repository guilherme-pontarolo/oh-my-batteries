"""Leitura do config.toml (com valores padrão) e gravação da escolha de canto."""
import os
import re
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(ROOT, "config.toml")

CORNERS = {
    "inferior-direito": "Inferior direito",
    "inferior-esquerdo": "Inferior esquerdo",
    "superior-direito": "Superior direito",
    "superior-esquerdo": "Superior esquerdo",
}

DEFAULTS = {
    "texto_carregado": "Carregado — pode tirar do cabo",
    "intervalo_consulta": 60,
    "popup": {
        "canto": "inferior-direito",
        "margem": 16,
        "duracao": 5,
        "duracao_critico": 10,
        "segurar_em_tela_cheia": True,
    },
    "alerta": [
        {"nivel": 50, "texto": "Metade da bateria"},
        {"nivel": 30, "texto": "Carregue quando for conveniente"},
        {"nivel": 15, "texto": "Carregue hoje"},
        {"nivel": 5, "texto": "Vai acabar — carregue agora", "critico": True},
    ],
    "aparelhos": {},
}


def load(path=CONFIG_FILE):
    cfg = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    try:
        with open(path, "rb") as f:
            user = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError):
        user = {}
    for key, value in user.items():
        if isinstance(value, dict) and isinstance(cfg.get(key), dict):
            cfg[key].update(value)
        else:
            cfg[key] = value
    if cfg["popup"]["canto"] not in CORNERS:
        cfg["popup"]["canto"] = DEFAULTS["popup"]["canto"]
    return cfg


def save_corner(corner, path=CONFIG_FILE):
    """Troca só a linha `canto = ...` do arquivo, preservando os comentários."""
    if corner not in CORNERS:
        raise ValueError(corner)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return
    new, n = re.subn(r'(?m)^(\s*canto\s*=\s*)"[^"]*"', rf'\g<1>"{corner}"', text, count=1)
    if n:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
