"""Linux (X11) backend. Same functions as windows.py."""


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
