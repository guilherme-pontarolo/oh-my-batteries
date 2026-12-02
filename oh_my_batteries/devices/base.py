"""Contrato que todo aparelho implementa. Veja AGENTS.md para o passo a passo de adicionar um novo."""
from dataclasses import dataclass
from typing import Callable, Optional
import threading


@dataclass
class Reading:
    pct: int                  # 0–100
    charging: bool = False    # False também quando o aparelho não informa


class Device:
    #: chave usada no config.toml ([devices]) e no state.json — não mude depois de publicado
    id: str = ""
    #: nome exibido no pop-up e no ícone da bandeja
    name: str = ""
    #: desenho do aparelho: uma das chaves de render.GLYPHS ("mouse", "headset", ...)
    glyph: str = "mouse"
    #: resolução da bateria em %: 10 se o aparelho só informa 0, 10, 20...; 1 se informa exato
    step: int = 1
    #: "poll": o app chama read() a cada intervalo_consulta segundos
    #: "listen": o app roda listen() numa thread; o aparelho avisa quando muda
    mode: str = "poll"
    #: every USB (vendor id, product id) the device can show up as (receiver, cable...): each needs a line in
    #: packaging/linux/70-oh-my-batteries.rules so Linux users can open it without root
    usb_ids: tuple = ()

    def read(self) -> Optional[Reading]:
        """(mode="poll") Lê a bateria agora. Retorna None se o aparelho não respondeu."""
        raise NotImplementedError

    def listen(self, on_reading: Callable[[Reading], None], on_offline: Callable[[str], None],
               stop: threading.Event) -> None:
        """(mode="listen") Fica escutando até `stop` ser sinalizado.

        Chame on_reading(Reading) a cada nova leitura e on_offline(motivo) quando o aparelho sumir.
        `motivo` é uma chave de i18n.py ("offline.off", "offline.receiver", ...) ou um texto livre.
        Pode lançar OSError se o receptor for removido: o app espera alguns segundos e chama de novo.
        """
        raise NotImplementedError
