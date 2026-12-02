"""Windows backend: fullscreen, work area, windows that never take focus, single instance."""
import ctypes
import os
import subprocess
import winsound
from ctypes import wintypes

__all__ = ["enable_dpi_awareness", "is_fullscreen", "work_area", "make_no_activate", "move_topmost",
           "has_file_association", "open_text_file", "acquire_single_instance", "user_config_root",
           "ui_language", "play_wav", "system_font_paths", "set_screen_size", "set_color_key", "shape_to",
           "start_tray", "TRAY_TOOLTIP"]

TRAY_TOOLTIP = True  # hovering the tray icon shows its title

user32 = ctypes.windll.user32
_SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


def user_config_root():
    return os.environ.get("APPDATA") or os.path.expanduser("~/.config")


def system_font_paths(bold):
    """Segoe UI (semibold for numbers), then Arial."""
    names = ("segoeuisb.ttf", "segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")
    fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    return [os.path.join(fonts, name) for name in names]


def play_wav(path):
    """Plays a .wav without waiting (never the default beep if the file is bad)."""
    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)


def ui_language():
    """Windows UI language: "pt" for any Portuguese locale, else "en"."""
    try:
        primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
    except Exception:
        return "en"
    return {0x16: "pt"}.get(primary, "en")


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def is_fullscreen():
    """True se há jogo/vídeo/app em tela cheia (exclusiva ou janela sem bordas cobrindo o monitor)."""
    try:
        state = ctypes.c_int()
        # 2 = app em tela cheia, 3 = Direct3D tela cheia exclusiva, 4 = modo apresentação
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0 and state.value in (2, 3, 4):
            return True
    except Exception:
        pass
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    if cls.value in _SHELL_CLASSES:
        return False
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    mi = _MONITORINFO()
    mi.cbSize = ctypes.sizeof(mi)
    user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi))
    m = mi.rcMonitor
    return rect.left <= m.left and rect.top <= m.top and rect.right >= m.right and rect.bottom >= m.bottom


def work_area():
    """Área útil do monitor principal (sem a barra de tarefas): (left, top, right, bottom)."""
    r = wintypes.RECT()
    user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
    return r.left, r.top, r.right, r.bottom


def start_tray(icons, root):
    """Shows the tray icons; each runs its own message loop thread."""
    for icon in icons:
        icon.run_detached()
        icon.visible = True


def set_screen_size(width, height):
    """Only needed on Linux (fallback work area)."""


def set_color_key(window, color):
    """Pixels of this colour become transparent (the card's rounded corners)."""
    window.wm_attributes("-transparentcolor", color)


def shape_to(window, image, key):
    """Only needed on Linux: the colour key already cuts the corners here."""


def _hwnd(window):
    return int(window.wm_frame(), 16)


def make_no_activate(window):
    """A janela nunca recebe o foco e não aparece na barra de tarefas / Alt+Tab."""
    hwnd = _hwnd(window)
    GWL_EXSTYLE, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW = -20, 0x08000000, 0x00000080
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)


def move_topmost(window, x, y):
    hwnd = _hwnd(window)
    HWND_TOPMOST, SWP_NOSIZE, SWP_NOACTIVATE, SWP_SHOWWINDOW = -1, 0x1, 0x10, 0x40
    user32.SetWindowPos(hwnd, HWND_TOPMOST, x, y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)


def has_file_association(ext):
    """True if Windows knows which app opens files with this extension (e.g. ".toml")."""
    ASSOCF_INIT_IGNOREUNKNOWN, ASSOCSTR_EXECUTABLE = 0x400, 2
    size = wintypes.DWORD(260)
    buf = ctypes.create_unicode_buffer(size.value)
    try:
        hr = ctypes.windll.shlwapi.AssocQueryStringW(ASSOCF_INIT_IGNOREUNKNOWN, ASSOCSTR_EXECUTABLE, ext, None,
                                                     buf, ctypes.byref(size))
    except Exception:
        return False
    return hr == 0 and bool(buf.value)


def open_text_file(path):
    """Opens with the user's default app for the extension, or Notepad if there is none (no "open with" prompt)."""
    if has_file_association(os.path.splitext(path)[1]):
        os.startfile(path)
    else:
        subprocess.Popen(["notepad.exe", path])


def acquire_single_instance(name="Local\\oh-my-batteries", wait_seconds=10):
    """Named mutex so only one copy runs. Waits a bit for a previous copy that is still closing (restart).
    Returns the handle (keep it alive) or None if another copy is still running."""
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    handle = kernel32.CreateMutexW(None, False, name)
    WAIT_OBJECT_0, WAIT_ABANDONED = 0, 0x80
    if kernel32.WaitForSingleObject(handle, int(wait_seconds * 1000)) in (WAIT_OBJECT_0, WAIT_ABANDONED):
        return handle
    kernel32.CloseHandle(handle)
    return None
