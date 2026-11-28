"""Lançador sem janela de console: pythonw iniciar.pyw (é o que o "Iniciar com o Windows" usa)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from oh_my_batteries.app import main  # noqa: E402

main()
