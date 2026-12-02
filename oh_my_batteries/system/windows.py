"""Windows backend: fullscreen, work area, windows that never take focus, single instance."""
import ctypes
import os
import struct
import subprocess
import tkinter as tk
import winsound
from ctypes import wintypes

__all__ = ["enable_dpi_awareness", "is_fullscreen", "work_area", "make_no_activate", "move_topmost",
           "has_file_association", "open_text_file", "acquire_single_instance", "user_config_root",
           "ui_language", "play_wav", "system_font_paths", "set_screen_size", "popup_window", "paint",
           "set_opacity", "start_tray", "load_pystray",
           "tray_text", "TRAY_TOOLTIP"]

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


def load_pystray():
    import pystray
    return pystray


def tray_text(text):
    """Any text fits a Windows tooltip."""
    return text


def start_tray(icons, root):
    """Shows the tray icons; each runs its own message loop thread."""
    for icon in icons:
        icon.run_detached()
        icon.visible = True


def set_screen_size(width, height):
    """Only needed on Linux (fallback work area)."""


def _hwnd(window):
    return int(window.wm_frame(), 16)


# The pop-up is a layered window drawn by UpdateLayeredWindow, the only way to get per-pixel transparency.
# Never use Tk's -alpha or -transparentcolor on it: they call SetLayeredWindowAttributes, which disables this.
class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


_gdi32 = ctypes.WinDLL("gdi32")
_layered = ctypes.WinDLL("user32")  # own instance: these argtypes don't leak into ctypes.windll.user32
_layered.GetDC.argtypes, _layered.GetDC.restype = [wintypes.HWND], wintypes.HDC
_layered.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_layered.UpdateLayeredWindow.argtypes = [
    wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT), ctypes.POINTER(wintypes.SIZE), wintypes.HDC,
    ctypes.POINTER(wintypes.POINT), wintypes.COLORREF, ctypes.POINTER(_BLENDFUNCTION), wintypes.DWORD]
_gdi32.CreateCompatibleDC.argtypes, _gdi32.CreateCompatibleDC.restype = [wintypes.HDC], wintypes.HDC
_gdi32.DeleteDC.argtypes = [wintypes.HDC]
_gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_char_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p),
                                    wintypes.HANDLE, wintypes.DWORD]
_gdi32.CreateDIBSection.restype = wintypes.HBITMAP
_gdi32.SelectObject.argtypes, _gdi32.SelectObject.restype = [wintypes.HDC, wintypes.HGDIOBJ], wintypes.HGDIOBJ
_gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]


def popup_window(root):
    return tk.Toplevel(root)


def _blend(opacity):
    return _BLENDFUNCTION(0, 0, round(255 * opacity), 1)  # AC_SRC_OVER, AC_SRC_ALPHA


def paint(window, image, opacity=1.0):
    """Shows the RGBA image as the whole window, each pixel with its own transparency."""
    w, h = image.size
    # BITMAPINFOHEADER: 32 bits, negative height = first row on top
    header = struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    screen = _layered.GetDC(None)
    dc = _gdi32.CreateCompatibleDC(screen)
    bits = ctypes.c_void_p()
    bitmap = _gdi32.CreateDIBSection(dc, header, 0, ctypes.byref(bits), None, 0)
    try:
        if not bitmap:
            return
        data = image.convert("RGBa").tobytes("raw", "BGRa")  # premultiplied, as Windows expects
        ctypes.memmove(bits, data, len(data))
        old = _gdi32.SelectObject(dc, bitmap)
        _layered.UpdateLayeredWindow(_hwnd(window), screen, None, ctypes.byref(wintypes.SIZE(w, h)), dc,
                                     ctypes.byref(wintypes.POINT(0, 0)), 0, ctypes.byref(_blend(opacity)), 2)
        _gdi32.SelectObject(dc, old)
    finally:
        if bitmap:
            _gdi32.DeleteObject(bitmap)
        _gdi32.DeleteDC(dc)
        _layered.ReleaseDC(None, screen)


def set_opacity(window, opacity):
    """Fades the painted window as a whole."""
    _layered.UpdateLayeredWindow(_hwnd(window), None, None, None, None, None, 0, ctypes.byref(_blend(opacity)), 2)


def make_no_activate(window):
    """A janela nunca recebe o foco e não aparece na barra de tarefas / Alt+Tab. Também vira "layered" (paint)."""
    hwnd = _hwnd(window)
    GWL_EXSTYLE, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_LAYERED = -20, 0x08000000, 0x80, 0x80000
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_LAYERED)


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
