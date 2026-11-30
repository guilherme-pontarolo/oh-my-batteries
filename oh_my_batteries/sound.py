"""Alert sounds: picks the .wav for each kind and plays it without blocking. Sound must never break the app."""
import os

from . import paths

try:
    import winsound
except ImportError:  # not on Windows (tests)
    winsound = None


def resolve(kind, cfg):
    """Path of the .wav for "low", "critical" or "charged": the user's file if it exists, else the built-in one.
    None when sounds are off."""
    options = cfg["sound"]
    if not options["enabled"]:
        return None
    custom = options.get(kind)
    if custom:
        custom = os.path.expandvars(custom)
        if not os.path.isabs(custom):
            custom = os.path.join(paths.user_dir(), custom)
        if os.path.isfile(custom):
            return custom
    path = os.path.join(paths.APP_DIR, "sounds", f"{kind}.wav")
    return path if os.path.isfile(path) else None


def play(kind, cfg):
    if kind is None or winsound is None:
        return
    try:
        path = resolve(kind, cfg)
        if path:
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except Exception:
        pass
