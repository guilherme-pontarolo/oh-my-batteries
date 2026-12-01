"""The hidapi module devices should use: `from ._hid import hid`.

The hidapi wheel ships two modules with the same API. On Linux `hid` is the libusb backend, which reports no
usage pages and detaches the kernel driver from the interface it opens (the mouse or headset could stop
working); `hidraw` goes through the kernel's hidraw driver instead, which the udev rule grants access to.
On Windows there is only `hid`.
"""
import importlib
import sys


def module_name(platform):
    return "hidraw" if platform.startswith("linux") else "hid"


hid = importlib.import_module(module_name(sys.platform))
