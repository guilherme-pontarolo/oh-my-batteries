"""Linux (X11) backend. Same functions as windows.py."""
import os


def user_config_root():
    return os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")


def ui_language():
    """Locale from the environment (LC_ALL, LC_MESSAGES, LANG, as glibc does): "pt" for any pt_*, else "en"."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var, "")
        if value and value not in ("C", "POSIX") and not value.startswith("C."):
            return "pt" if value.lower().startswith("pt") else "en"
    return "en"


def enable_dpi_awareness():
    pass


def is_fullscreen():
    raise NotImplementedError


def work_area():
    raise NotImplementedError


def make_no_activate(window):
    raise NotImplementedError


def move_topmost(window, x, y):
    raise NotImplementedError


def open_text_file(path):
    raise NotImplementedError


def acquire_single_instance(name="oh-my-batteries", wait_seconds=10):
    raise NotImplementedError
