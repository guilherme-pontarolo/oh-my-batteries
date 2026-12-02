"""Everything that depends on the operating system. The rest of the app only calls the functions re-exported here.

Backends (`windows.py`, `linux.py`) provide the same functions:
  enable_dpi_awareness(), is_fullscreen(), work_area(), make_no_activate(window), move_topmost(window, x, y),
  popup_window(root) -> Toplevel, paint(window, rgba_image, opacity), set_opacity(window, opacity),
  load_pystray(), start_tray(icons, root), tray_text(text), TRAY_TOOLTIP, play_wav(path), ui_language(),
  system_font_paths(bold), user_config_root(), set_screen_size(width, height),
  open_text_file(path), acquire_single_instance(name, wait_seconds)
"""
import sys


def backend_for(platform):
    return "windows" if platform == "win32" else "linux"


BACKEND = backend_for(sys.platform)

if BACKEND == "windows":
    from .windows import *  # noqa: F401,F403
else:
    from .linux import *  # noqa: F401,F403
