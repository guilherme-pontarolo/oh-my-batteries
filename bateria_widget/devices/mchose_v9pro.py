"""Fone MCHOSE V9 Pro.

USB 291D:385D (receptor 2.4 GHz), interface 0, coleção HID usage page 0xFF90.
O fone não responde a perguntas de bateria: ele avisa sozinho quando conecta ou quando o nível muda.
  55 65 PP 02  -> ligado, bateria PP em %
  55 65 00 1A  -> fone desligado / fora de alcance
  55 11 02     -> fone conectou ao receptor (a bateria vem na mensagem seguinte)
O status de carga ainda não foi mapeado: todas as mensagens vão para eventos_fone.log para ajudar.
Com só o cabo (sem o receptor) o fone não aparece para o PC.
"""
import os
import time

import hid

from ..config import ROOT
from .base import Device, Reading

VID, PID, USAGE_PAGE = 0x291D, 0x385D, 0xFF90
EVENT_LOG = os.path.join(ROOT, "eventos_fone.log")


def _log(data):
    try:
        with open(EVENT_LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {data}\n")
    except OSError:
        pass


class MchoseV9Pro(Device):
    id = "mchose_v9pro"
    name = "Fone V9 Pro"
    glyph = "fone"
    step = 1
    mode = "listen"

    def listen(self, on_reading, on_offline, stop):
        path = next((d["path"] for d in hid.enumerate(VID, PID) if d["usage_page"] == USAGE_PAGE), None)
        if path is None:
            on_offline("receptor não conectado")
            stop.wait(10)
            return
        h = hid.device()
        try:
            h.open_path(path)
            while not stop.is_set():
                r = h.read(65, 1000)
                if not r:
                    continue
                data = bytes(r[:8])
                _log(data.hex(" "))
                if data[0] == 0x55 and data[1] == 0x65:
                    if data[3] == 0x1A:
                        on_offline("fone desligado ou fora de alcance")
                    else:
                        on_reading(Reading(pct=min(data[2], 100)))
        finally:
            h.close()
