"""Reads config.toml (merged over defaults) and saves the chosen screen corner."""
import os
import re
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(ROOT, "config.toml")

CORNERS = ("bottom-right", "bottom-left", "top-right", "top-left")

DEFAULTS = {
    "language": "auto",
    "poll_interval": 60,
    "alert_when_charged": True,
    "popup": {
        "corner": "bottom-right",
        "margin": 16,
        "duration": 5,
        "critical_duration": 10,
        "hold_while_fullscreen": True,
    },
    "alert": [
        {"level": 50},
        {"level": 30},
        {"level": 15},
        {"level": 5, "critical": True},
    ],
    "devices": {},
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
    if cfg["popup"]["corner"] not in CORNERS:
        cfg["popup"]["corner"] = DEFAULTS["popup"]["corner"]
    return cfg


def save_corner(corner, path=CONFIG_FILE):
    """Rewrites only the `corner = ...` line, keeping the comments."""
    if corner not in CORNERS:
        raise ValueError(corner)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return
    new, n = re.subn(r'(?m)^(\s*corner\s*=\s*)"[^"]*"', rf'\g<1>"{corner}"', text, count=1)
    if n:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


def mtime(path=CONFIG_FILE):
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def is_valid(path=CONFIG_FILE):
    """True if the file parses (used to ignore half-saved edits)."""
    try:
        with open(path, "rb") as f:
            tomllib.load(f)
        return True
    except (OSError, tomllib.TOMLDecodeError):
        return False
