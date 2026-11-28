"""Start with Windows: a value under HKCU\\...\\Run (the installer's checkbox writes the same value)."""
import os
import sys

from . import paths

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "OhMyBatteries"
SETTINGS_KEY = r"Software\OhMyBatteries"  # the installer leaves its choices here
LEGACY_VBS = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup\BateriaWidget.vbs")


def launch_command():
    """Command line that starts the app without a console window."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(pyw):
        pyw = sys.executable
    return f'"{pyw}" "{os.path.join(paths.SOURCE_ROOT, "run.pyw")}"'


def _key(write=False):
    import winreg
    if write:  # the Run key may not exist yet on a fresh profile
        return winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                                  winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE)
    return winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE)


def is_enabled():
    import winreg
    try:
        with _key() as k:
            winreg.QueryValueEx(k, VALUE_NAME)
        return True
    except OSError:
        return False


def enable():
    import winreg
    with _key(write=True) as k:
        winreg.SetValueEx(k, VALUE_NAME, 0, winreg.REG_SZ, launch_command())


def disable():
    import winreg
    try:
        with _key(write=True) as k:
            winreg.DeleteValue(k, VALUE_NAME)
    except OSError:
        pass


def refresh():
    """Keeps an enabled entry pointing at the current install/launcher, and replaces the old .vbs shortcut."""
    if os.path.exists(LEGACY_VBS):
        try:
            os.remove(LEGACY_VBS)
        except OSError:
            pass
        enable()
    elif is_enabled():
        enable()


def apply_installer_corner():
    """Applies (once) the alert corner picked in the installer. Returns the corner applied, or None."""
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
