"""Where things live.

* App files (code, default_config.toml) sit next to this module — inside the install folder when frozen.
* User data (config.toml, state.json, headset_events.log) lives in %APPDATA%\\oh-my-batteries on Windows and
  $XDG_CONFIG_HOME/oh-my-batteries (~/.config/...) on Linux, both for the installed app and when running from
  source. OMB_HOME overrides it (used by tests).
"""
import os
import shutil
import sys

from . import system

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG = os.path.join(APP_DIR, "default_config.toml")
# repository root when running from source (where run.pyw is); unused when frozen
SOURCE_ROOT = os.path.dirname(APP_DIR)
FROZEN = bool(getattr(sys, "frozen", False))


def user_dir():
    path = os.environ.get("OMB_HOME") or os.path.join(system.user_config_root(), "oh-my-batteries")
    os.makedirs(path, exist_ok=True)
    return path


def config_file():
    return os.path.join(user_dir(), "config.toml")


def state_file():
    return os.path.join(user_dir(), "state.json")


def event_log():
    return os.path.join(user_dir(), "headset_events.log")


def ensure_user_config():
    """Copies the default config to the user dir the first time. Returns its path."""
    path = config_file()
    if not os.path.exists(path):
        shutil.copyfile(DEFAULT_CONFIG, path)
    return path


def migrate_legacy(old_root):
    """One-time move of data from the old source-checkout layout (bateria-widget) into the user dir."""
    moves = (("estado.json", state_file()), ("eventos_fone.log", event_log()), ("config.toml", config_file()))
    for old_name, new_path in moves:
        old_path = os.path.join(old_root, old_name)
        if os.path.isfile(old_path) and not os.path.exists(new_path):
            try:
                shutil.move(old_path, new_path)
            except OSError:
                pass


def prepare_user_data(old_root=SOURCE_ROOT):
    """Run once at startup: migrate legacy files first, then fill in the default config if still missing."""
    migrate_legacy(old_root)
    return ensure_user_config()
