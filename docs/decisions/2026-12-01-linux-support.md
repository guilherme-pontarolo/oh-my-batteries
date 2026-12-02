# Linux support

## Why
To use the same mouse and headset on an Ubuntu machine, with a one-command install and no change to what the app does
on Windows. Validated on Ubuntu 24.04 (X11) with both supported devices.

## Decisions
- **One package for the operating system**, `oh_my_batteries/system/`: `windows.py` and `linux.py` expose the same
  functions and `sys.platform` picks one. The rest of the app doesn't know which one is running.
- **No new Python dependency.** Linux uses the desktop's own tools (`xprop`, `xrandr`, `xdg-open`, `fc-match`,
  `paplay`/`pw-play`/`aplay`) and libX11/libXext through `ctypes`. A missing tool only disables its feature.
- **X11 first.** On Wayland there is no general way for an app to place its own window or see another app's fullscreen
  state.
- **hidapi's `hidraw` backend** (`devices/_hid.py`). On Linux, the wheel's `hid` module is the libusb backend: it
  reports no usage page, which the devices are found by, and it detaches the kernel driver.
- **udev rule with `TAG+="uaccess"`**: access for the user at the computer, instead of `MODE="0666"` for everyone. The
  file name must sort before `73-seat-late.rules`, where systemd applies the tag. It was first named `99-…`; that is the
  likely reason the mouse stopped answering after a reinstall, and it answered again after the rename.
- **Install with `pipx` from a script**, not a `.deb`, AppImage or Flatpak: the tray needs the system's PyGObject, the
  udev rule needs root anyway, and a sandbox makes raw HID access harder. `--system-site-packages` gives access to
  PyGObject; `--force-reinstall` keeps every other dependency out of the system's older copies.
- **Tray:** pystray's AppIndicator backend needs a running GLib loop, so it is pumped from the Tk loop. AppIndicator has
  no tooltip, so the device's status is the first line of its menu.
- **Text layout:** always Pillow's `BASIC`. Loading GTK replaces Pillow's FreeType with the system's, and the `raqm`
  engine then measured "90%" as 547,807 pixels wide.

## Pop-up corners (Windows too)
The corners used to be cut against a near-black key colour, which left a dark staircase. The card is now RGBA and each
pixel keeps its own transparency:
- Windows: `UpdateLayeredWindow`. Tk's `-alpha` and `-transparentcolor` must not be used on that window.
- Linux: a 32-bit window with the card as its X background. Fully transparent pixels are also cut with the SHAPE
  extension, for desktops without a compositor.

Rejected: Windows 11's own rounded corners (nothing on Windows 10, and a fixed radius).

## Out of scope
Native Wayland, packages for other distributions, and publishing on PyPI.
