"""Linux (X11) backend. Same functions as windows.py."""
import ctypes
import logging
import os
import re
import shutil
import subprocess
import sys
import time
import tkinter as tk

TRAY_TOOLTIP = False  # AppIndicator shows no title on hover: the app puts it in the menu

# first one found plays the alert; all ship with PulseAudio / PipeWire / ALSA respectively
_PLAYERS = (("paplay",), ("pw-play",), ("aplay", "-q"))


_DEJAVU_DIRS = ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/TTF")  # Debian/Ubuntu, Arch/Fedora


def system_font_paths(bold):
    """Font files to try for the pop-up card: fontconfig's pick for sans, then DejaVu Sans."""
    found = []
    if shutil.which("fc-match"):
        try:
            done = subprocess.run(["fc-match", "-f", "%{file}", "sans:bold" if bold else "sans"],
                                  capture_output=True, text=True, timeout=5)
            if done.stdout.strip():
                found.append(done.stdout.strip())
        except (OSError, subprocess.SubprocessError):
            pass
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return found + [f"{d}/{name}" for d in _DEJAVU_DIRS]


def play_wav(path):
    """Plays a .wav without waiting. Does nothing when no player is installed."""
    for name, *flags in _PLAYERS:
        exe = shutil.which(name)
        if exe:
            subprocess.Popen([exe, *flags, path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            return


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


# ------------------------------------------------------------------ X11 window helpers
# Queries go through the desktop's own xprop / xrandr (no Python dependency). On Wayland-only apps or without
# those tools they fail quietly: no fullscreen hold, work area = whole screen.
_screen = (1920, 1080)
_MONITOR = re.compile(r"(\d+)/\d+x(\d+)/\d+\+(\d+)\+(\d+)")


def _run(args):
    """stdout of a short X query, or None if the program is missing or fails."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=1)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def set_screen_size(width, height):
    """Fallback work area when the window manager doesn't publish one (the pop-up passes Tk's screen size)."""
    global _screen
    _screen = (width, height)


def is_fullscreen():
    """True if the focused window is fullscreen (_NET_WM_STATE_FULLSCREEN)."""
    active = re.search(r"#\s*(0x[0-9a-fA-F]+)", _run(["xprop", "-root", "_NET_ACTIVE_WINDOW"]) or "")
    if not active or int(active.group(1), 16) == 0:
        return False
    return "_NET_WM_STATE_FULLSCREEN" in (_run(["xprop", "-id", active.group(1), "_NET_WM_STATE"]) or "")


def _primary_monitor():
    """(left, top, right, bottom) of the primary monitor (the first one if none is marked), or None."""
    lines = (_run(["xrandr", "--listmonitors"]) or "").splitlines()[1:]
    for line in sorted(lines, key=lambda s: "*" not in s):
        m = _MONITOR.search(line)
        if m:
            w, h, x, y = map(int, m.groups())
            return x, y, x + w, y + h
    return None


def work_area():
    """Usable area (without panels/docks) of the primary monitor: (left, top, right, bottom)."""
    area = (0, 0) + _screen
    out = _run(["xprop", "-root", "_NET_WORKAREA"]) or ""
    nums = re.findall(r"\d+", out.split("=", 1)[1]) if "=" in out else []
    if len(nums) >= 4:
        x, y, w, h = map(int, nums[:4])
        area = (x, y, x + w, y + h)
    mon = _primary_monitor()
    if mon:
        clipped = (max(area[0], mon[0]), max(area[1], mon[1]), min(area[2], mon[2]), min(area[3], mon[3]))
        if clipped[0] < clipped[2] and clipped[1] < clipped[3]:
            area = clipped
    return area


def popup_window(root):
    """A 32-bit window, so each pixel has its own transparency (Tk falls back to 24 bits if there is none).
    No Tk background: paint() draws everything."""
    return tk.Toplevel(root, visual="truecolor 32", bg="", bd=0, highlightthickness=0)


def set_opacity(window, opacity):
    window.wm_attributes("-alpha", opacity)


def make_no_activate(window):
    """The pop-up is override-redirect (the window manager never focuses it); the type helps compositors."""
    try:
        window.wm_attributes("-type", "notification")
    except Exception:
        pass


def move_topmost(window, x, y):
    window.lift()


def _shape_mask(image, min_alpha):
    """1-bit XBM data (rows padded to bytes, least significant bit first): 1 where alpha >= min_alpha."""
    w, h = image.size
    alpha = image.getchannel("A").load()
    row_bytes = (w + 7) // 8
    data = bytearray(row_bytes * h)
    for y in range(h):
        base = y * row_bytes
        for x in range(w):
            if alpha[x, y] >= min_alpha:
                data[base + x // 8] |= 1 << (x % 8)
    return bytes(data)


_x11 = None


def _xlib():
    """(libX11, libXext, display) for paint(), or False if unavailable."""
    global _x11
    if _x11 is None:
        try:
            x11, xext = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXext.so.6")
            x11.XOpenDisplay.restype = ctypes.c_void_p
            x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
            x11.XCreateBitmapFromData.restype = ctypes.c_ulong
            x11.XCreateBitmapFromData.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_char_p,
                                                  ctypes.c_uint, ctypes.c_uint]
            x11.XFreePixmap.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            x11.XFlush.argtypes = [ctypes.c_void_p]
            xext.XShapeCombineMask.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                               ctypes.c_int, ctypes.c_ulong, ctypes.c_int]
            ulong_p = ctypes.POINTER(ctypes.c_ulong)
            x11.XQueryTree.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ulong_p, ulong_p,
                                       ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint)]
            x11.XFree.argtypes = [ctypes.c_void_p]
            x11.XCreatePixmap.restype = ctypes.c_ulong
            x11.XCreatePixmap.argtypes = [ctypes.c_void_p, ctypes.c_ulong] + [ctypes.c_uint] * 3
            x11.XCreateGC.restype = ctypes.c_void_p
            x11.XCreateGC.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
            x11.XFreeGC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            x11.XCreateImage.restype = ctypes.c_void_p
            x11.XCreateImage.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int,
                                         ctypes.c_char_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_int]
            x11.XPutImage.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p] + \
                [ctypes.c_int] * 4 + [ctypes.c_uint] * 2
            x11.XSetWindowBackgroundPixmap.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong]
            x11.XClearWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            display = x11.XOpenDisplay(None)
            _x11 = (x11, xext, display) if display else False
        except (OSError, AttributeError):
            _x11 = False
    return _x11


def _wrapper(x11, display, wid):
    """The window Tk wraps around a toplevel: the one actually on screen. `wid` itself if there is none."""
    root, parent, children, count = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_void_p(), ctypes.c_uint()
    if not x11.XQueryTree(display, wid, ctypes.byref(root), ctypes.byref(parent), ctypes.byref(children),
                          ctypes.byref(count)):
        return wid
    if children:
        x11.XFree(children)
    return parent.value if parent.value not in (0, root.value) else wid


def paint(window, image, opacity=1.0):
    """Shows the RGBA image as the whole window. It becomes the window's X background, so the server redraws it
    by itself. Fully transparent pixels are also cut out (SHAPE): without a compositor they would be black.
    The window keeps its opacity from set_opacity()."""
    lib = _xlib()
    if not lib:
        return
    x11, xext, display = lib
    wid, depth, (w, h) = window.winfo_id(), window.winfo_depth(), image.size
    data = image.convert("RGBa").tobytes("raw", "BGRa")  # premultiplied, as compositors expect
    pixmap = x11.XCreatePixmap(display, wid, w, h, depth)
    gc = x11.XCreateGC(display, pixmap, 0, None)
    ximage = x11.XCreateImage(display, None, depth, 2, 0, data, w, h, 32, w * 4)  # ZPixmap
    x11.XPutImage(display, pixmap, gc, ximage, 0, 0, 0, 0, w, h)
    x11.XSetWindowBackgroundPixmap(display, wid, pixmap)
    x11.XClearWindow(display, wid)
    x11.XFree(ximage)  # only the struct: the pixels belong to Python
    x11.XFreeGC(display, gc)
    x11.XFreePixmap(display, pixmap)
    outer = _wrapper(x11, display, wid)
    mask = x11.XCreateBitmapFromData(display, outer, _shape_mask(image, 1 if depth == 32 else 128), w, h)
    xext.XShapeCombineMask(display, outer, 0, 0, 0, mask, 0)  # ShapeBounding, ShapeSet
    x11.XFreePixmap(display, mask)
    x11.XFlush(display)


def load_pystray():
    """pystray with the best tray available. It only skips a backend on ImportError, but a missing Gtk/AppIndicator
    typelib raises ValueError: then the plain X11 backend (icons without a menu) is used."""
    try:
        import pystray
    except Exception:
        for name in [m for m in sys.modules if m.split(".")[0] == "pystray"]:
            del sys.modules[name]
        os.environ["PYSTRAY_BACKEND"] = "xorg"
        try:
            import pystray
        finally:
            del os.environ["PYSTRAY_BACKEND"]  # not for the copy started by a restart
    return pystray


def tray_text(text):
    """The text as the tray can take it: pystray's X11 backend fails on anything outside latin-1."""
    import pystray
    if pystray.Icon.__module__ != "pystray._xorg":
        return text
    return text.replace("—", "-").replace("…", "...").encode("latin-1", "replace").decode("latin-1")


def _tray_host():
    """False if no desktop component shows AppIndicator icons (GNOME without the extension)."""
    try:
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        return bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "NameHasOwner",
                             GLib.Variant("(s)", ("org.kde.StatusNotifierWatcher",)), None, Gio.DBusCallFlags.NONE,
                             1000, None).unpack()[0]
    except Exception:
        return True  # can't tell


def _hint(key):
    from ..i18n import t  # lazy: i18n imports this package
    print(t(key), file=sys.stderr)


_GLIB_TRAY_BACKENDS = ("pystray._appindicator", "pystray._gtk")


def start_tray(icons, root):
    """Shows the tray icons. pystray's AppIndicator/GTK backends only queue work on the GLib main context and
    expect the caller to run it: it is pumped from the Tk loop, so GTK and Tk share the main thread.
    Visibility is left to pystray's default setup, which shows each icon once its backend is ready."""
    glib = any(type(icon).__module__ in _GLIB_TRAY_BACKENDS for icon in icons)
    if icons and not glib:
        _hint("log.no_menu")
        logging.getLogger("pystray").setLevel(logging.CRITICAL)  # a traceback per icon when there is no tray
    for icon in icons:
        icon.run_detached()
    if not glib:
        return  # xorg backend runs its own thread
    if not _tray_host():
        _hint("log.no_tray")
    from gi.repository import GLib
    context = GLib.MainContext.default()

    def pump():
        try:
            while context.iteration(False):
                pass
        finally:
            root.after(50, pump)

    pump()


def open_text_file(path):
    """Opens with the desktop's default app for the file. Does nothing without xdg-open."""
    exe = shutil.which("xdg-open")
    if exe:
        subprocess.Popen([exe, path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)


def acquire_single_instance(name="oh-my-batteries", wait_seconds=10):
    """Exclusive flock on <user dir>/<name>.lock so only one copy runs. Waits a bit for a previous copy that is
    still closing (restart). Returns the open file (keep it alive) or None if another copy is still running.
    The kernel drops the lock when the process dies, so a file left behind by a crash never blocks."""
    import fcntl
    from .. import paths  # lazy: paths imports this package
    f = open(os.path.join(paths.user_dir(), f"{name}.lock"), "a+")
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            if time.monotonic() >= deadline:
                f.close()
                return None
            time.sleep(0.1)
            continue
        f.truncate(0)
        f.write(f"{os.getpid()}\n")
        f.flush()
        return f
