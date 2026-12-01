"""Start with the session.

* Windows: a value under HKCU\\...\\Run (the installer's checkbox writes the same value).
* Linux: an XDG autostart entry, ~/.config/autostart/oh-my-batteries.desktop.
"""
import os
import sys

from . import paths, system
from .system import linux as _linux

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "OhMyBatteries"
SETTINGS_KEY = r"Software\OhMyBatteries"  # the installer leaves its choices here
LEGACY_VBS = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup\BateriaWidget.vbs")
DESKTOP_NAME = "oh-my-batteries.desktop"


def _windows():
    return system.BACKEND == "windows"


def menu_key():
    """i18n key for the tray menu item ("Start with Windows" / "Start at login")."""
    return "menu.startup" if _windows() else "menu.startup.linux"


def launch_args():
    """Arguments that start the app without a console window."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    run_pyw = os.path.join(paths.SOURCE_ROOT, "run.pyw")
    if not os.path.exists(run_pyw):  # installed as a package (pipx)
        return [sys.executable, "-m", "oh_my_batteries"]
    python = sys.executable
    if _windows():
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.exists(pyw):
            python = pyw
    return [python, run_pyw]


def launch_command():
    """launch_args() as one command line (registry value / desktop Exec=), every argument quoted."""
    return " ".join(f'"{arg}"' for arg in launch_args())


# ------------------------------------------------------------------ Windows: registry
def _key(write=False):
    import winreg
    if write:  # the Run key may not exist yet on a fresh profile
        return winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                                  winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE)
    return winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE)


def _registry_command():
    import winreg
    try:
        with _key() as k:
            return winreg.QueryValueEx(k, VALUE_NAME)[0]
    except OSError:
        return None


def _registry_enable():
    import winreg
    with _key(write=True) as k:
        winreg.SetValueEx(k, VALUE_NAME, 0, winreg.REG_SZ, launch_command())


def _registry_disable():
    import winreg
    try:
        with _key(write=True) as k:
            winreg.DeleteValue(k, VALUE_NAME)
    except OSError:
        pass


# ------------------------------------------------------------------ Linux: XDG autostart
def _desktop_file():
    return os.path.join(_linux.user_config_root(), "autostart", DESKTOP_NAME)


def _desktop_command():
    try:
        with open(_desktop_file(), encoding="utf-8") as f:
            for line in f:
                if line.startswith("Exec="):
                    return line[len("Exec="):].rstrip("\n")
    except OSError:
        return None
    return None


def _desktop_enable():
    path = _desktop_file()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("[Desktop Entry]\nType=Application\nName=Oh My Batteries\n"
                f"Exec={launch_command()}\nTerminal=false\nX-GNOME-Autostart-enabled=true\n")


def _desktop_disable():
    try:
        os.remove(_desktop_file())
    except OSError:
        pass


# ------------------------------------------------------------------ public API
def registered_command():
    """Command line of the current entry, or None when start-at-login is off."""
    return _registry_command() if _windows() else _desktop_command()


def is_enabled():
    return registered_command() is not None


def enable():
    _registry_enable() if _windows() else _desktop_enable()


def disable():
    _registry_disable() if _windows() else _desktop_disable()


def refresh():
    """Keeps an enabled entry pointing at the current install/launcher, and replaces the old .vbs shortcut."""
    if _windows() and os.path.exists(LEGACY_VBS):
        try:
            os.remove(LEGACY_VBS)
        except OSError:
            pass
        enable()
    elif registered_command() not in (None, launch_command()):
        enable()  # only when it changed: rewriting autostart entries on every launch looks like malware


def apply_installer_corner():
    """Applies (once) the alert corner picked in the Windows installer. Returns the corner applied, or None."""
    if not _windows():
        return None
    import winreg
    from . import config
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SETTINGS_KEY, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as k:
            corner, _ = winreg.QueryValueEx(k, "InstallerCorner")
            winreg.DeleteValue(k, "InstallerCorner")
    except OSError:
        return None
    if corner not in config.CORNERS:
        return None
    paths.ensure_user_config()
    config.save_corner(corner)
    return corner
