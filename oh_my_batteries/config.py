"""Reads config.toml (merged over defaults) and saves the options changed from the tray menu."""
import os
import re
import tomllib

from . import paths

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
    "sound": {"enabled": True, "low": "", "critical": "", "charged": ""},
    "alert": [
        {"level": 50},
        {"level": 30},
        {"level": 15},
        {"level": 5, "critical": True},
    ],
    "devices": {},
}


def load(path=None):
    path = path or paths.config_file()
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


def save_corner(corner, path=None):
    """Rewrites only the `corner = ...` line, keeping the comments."""
    if corner not in CORNERS:
        raise ValueError(corner)
    path = path or paths.config_file()
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return
    new, n = re.subn(r'(?m)^(\s*corner\s*=\s*)"[^"]*"', rf'\g<1>"{corner}"', text, count=1)
    if n:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


def save_sound_enabled(enabled, path=None):
    """Rewrites only `enabled` inside [sound] (adding what's missing), keeping the comments."""
    path = path or paths.config_file()
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return
    value = "true" if enabled else "false"
    header = re.search(r"(?m)^[ \t]*\[sound\][ \t]*(?:#.*)?$", text)
    if header is None:
        new = f"{text.rstrip()}\n\n[sound]\nenabled = {value}\n"
    else:
        following = re.compile(r"(?m)^[ \t]*\[").search(text, header.end())
        end = following.start() if following else len(text)
        body, n = re.subn(r'(?m)^([ \t]*enabled[ \t]*=[ \t]*)(?:"[^"\n]*"|[^\s#]+)', rf"\g<1>{value}",
                          text[header.end():end], count=1)
        if not n:
            body = f"\nenabled = {value}{body}"
        new = text[:header.end()] + body + text[end:]
    try:
        tomllib.loads(new)
    except tomllib.TOMLDecodeError:
        return  # unusual layout: better not to save than to break the user's file
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)


def mtime(path=None):
    path = path or paths.config_file()
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def is_valid(path=None):
    """True if the file parses (used to ignore half-saved edits)."""
    path = path or paths.config_file()
    try:
        with open(path, "rb") as f:
            tomllib.load(f)
        return True
    except (OSError, tomllib.TOMLDecodeError):
        return False
