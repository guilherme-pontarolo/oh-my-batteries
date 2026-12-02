"""The hidapi module devices should use: `from ._hid import hid`.

The hidapi wheel ships two modules with the same API. On Linux `hid` is the libusb backend, which reports no
usage pages and detaches the kernel driver from the interface it opens (the mouse or headset could stop
working); `hidraw` goes through the kernel's hidraw driver instead, which the udev rule grants access to.
On Windows there is only `hid`.
"""
import sys

# plain import statements, never importlib: PyInstaller must see them to bundle the module
if sys.platform.startswith("linux"):
    import hidraw as hid  # noqa: F401
else:
    import hid  # noqa: F401
