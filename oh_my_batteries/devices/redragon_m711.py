"""Mouse Redragon M711-PRO.

USB 25A7:FA07 (receptor 2.4 GHz) ou 25A7:FA08 (cabo), interface 1.
  pedido  : feature report de 17 bytes na coleção HID usage page 0xFF02
            08 04 00 00 00 00 00 00 00 00 00 00 00 00 00 00 <checksum>
  resposta: input report na coleção 0xFF01
            09 04 00 00 00 02 NIVEL CARREGANDO ... <checksum>
            NIVEL 0–10 (×10 = %), CARREGANDO 01/00
  checksum: (0x55 - soma dos 16 bytes anteriores) & 0xFF
"""
import time

from ._hid import hid
from .base import Device, Reading

VID = 0x25A7
PIDS = (0xFA08, 0xFA07)  # cabo primeiro, depois receptor


def _packet(cmd):
    b = [0x08, cmd] + [0] * 14
    b.append((0x55 - sum(b)) & 0xFF)
    return bytes(b)


class RedragonM711(Device):
    id = "redragon_m711"
    name = "Redragon M711-PRO"
    glyph = "mouse"
    step = 10
    mode = "poll"
    usb_ids = tuple((VID, pid) for pid in PIDS)

    def read(self):
        devs = hid.enumerate(VID)
        for pid in PIDS:
            cols = {d["usage_page"]: d for d in devs if d["product_id"] == pid and d["interface_number"] == 1}
            if 0xFF02 not in cols or 0xFF01 not in cols:
                continue
            rx, tx = hid.device(), hid.device()
            try:
                rx.open_path(cols[0xFF01]["path"])
                rx.set_nonblocking(True)
                while rx.read(64):  # descarta respostas antigas
                    pass
                tx.open_path(cols[0xFF02]["path"])
                if tx.send_feature_report(_packet(0x04)) < 0:
                    continue
                deadline = time.time() + 1.5
                while time.time() < deadline:
                    r = rx.read(64)
                    if r and len(r) >= 8 and r[0] == 0x09 and r[1] == 0x04:
                        return Reading(pct=min(r[6], 10) * 10, charging=bool(r[7]))
                    time.sleep(0.02)
            except OSError:
                pass
            finally:
                rx.close()
                tx.close()
        return None
