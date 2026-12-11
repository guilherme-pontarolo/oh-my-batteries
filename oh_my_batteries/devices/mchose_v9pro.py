"""MCHOSE V9 Pro headset.

The headset never answers battery queries: it pushes input reports on the HID collection with usage page 0xFF90.
It shows up through two USB paths, and the app listens to both at the same time:

  * 291D:385D — 2.4 GHz receiver. Pushes when the headset connects or the level changes.
  * 0D8C:0343 — headset plugged into the PC with its USB cable (charging + wired audio). Pushes every ~10 s.

Messages (first 4 bytes):
  55 65 PP 02  -> battery PP %, running on battery (PP is always a multiple of 10, and near a boundary it
                  flips between two neighbours for hours: 60, 50, 60, 50...)
  55 65 PP 03  -> battery PP %, charging
  55 65 00 1A  -> headset left the receiver (turned off, out of range, or started charging — it drops the
                  wireless link while charging, so this is ignored while the cable path is reporting)
  55 11 02     -> headset connected to the receiver (battery follows in the next message)
Charging from a wall adapter (not the PC) can't be seen: the headset just looks "off" to the receiver.
Every *new* message is appended to headset_events.log to help map anything not documented here.
"""
import os
import time

from .. import paths
from ._hid import hid
from .base import Device, Reading

SOURCES = {(0x291D, 0x385D): "receiver", (0x0D8C, 0x0343): "cable"}
USAGE_PAGE = 0xFF90
STATUS_CHARGING, STATUS_OFF = 0x03, 0x1A


def _log(source, data):
    try:
        with open(paths.event_log(), "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {source:8} {data.hex(' ')}\n")
    except OSError:
        pass


def _find():
    """{path: source} for every 0xFF90 collection currently plugged in."""
    found = {}
    for (vid, pid), source in SOURCES.items():
        for d in hid.enumerate(vid, pid):
            if d["usage_page"] == USAGE_PAGE:
                found[d["path"]] = source
    return found


class MchoseV9Pro(Device):
    id = "mchose_v9pro"
    name = "MCHOSE V9 Pro"
    glyph = "headset"
    step = 10
    mode = "listen"
    usb_ids = tuple(SOURCES)

    def listen(self, on_reading, on_offline, stop):
        open_ = {}        # path -> (source, hid.device)
        last_msg = {}     # source -> last message (to log only changes)
        last_cable = 0.0  # when the cable path last reported
        next_scan = 0.0
        reported_missing = False
        try:
            while not stop.is_set():
                now = time.time()
                if now >= next_scan:  # cable/receiver plugged or unplugged?
                    next_scan = now + 3
                    found = _find()
                    for path in [p for p in open_ if p not in found]:
                        open_.pop(path)[1].close()
                    for path, source in found.items():
                        if path not in open_:
                            h = hid.device()
                            try:
                                h.open_path(path)
                                h.set_nonblocking(True)
                                open_[path] = (source, h)
                            except OSError:
                                h.close()
                    if not open_ and not reported_missing:
                        on_offline("offline.receiver")
                    reported_missing = not open_
                for path, (source, h) in list(open_.items()):
                    try:
                        r = h.read(65)
                    except OSError:  # unplugged between scans
                        open_.pop(path)[1].close()
                        continue
                    if not r or len(r) < 4 or r[0] != 0x55:
                        continue
                    data = bytes(r[:8])
                    if last_msg.get(source) != data:
                        last_msg[source] = data
                        _log(source, data)
                    if r[1] != 0x65:
                        continue
                    pct, status = min(r[2], 100), r[3]
                    if source == "cable":
                        last_cable = now
                    if status == STATUS_OFF:
                        if now - last_cable > 25:  # cable path silent: really off / away
                            on_offline("offline.off")
                    else:
                        on_reading(Reading(pct=pct, charging=status == STATUS_CHARGING))
                stop.wait(0.05)
        finally:
            for _source, h in open_.values():
                h.close()
