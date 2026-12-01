"""Linux (X11) backend. Same functions as windows.py."""
import os
import shutil
import subprocess
import time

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


def is_fullscreen():
    raise NotImplementedError


def work_area():
    raise NotImplementedError


def make_no_activate(window):
    raise NotImplementedError


def move_topmost(window, x, y):
    raise NotImplementedError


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
