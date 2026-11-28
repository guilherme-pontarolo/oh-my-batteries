"""Registro dos aparelhos suportados. Para adicionar um novo, crie o módulo e inclua a classe em ALL."""
from .base import Device, Reading
from .mchose_v9pro import MchoseV9Pro
from .redragon_m711 import RedragonM711

ALL = [RedragonM711, MchoseV9Pro]

__all__ = ["ALL", "Device", "Reading"]
