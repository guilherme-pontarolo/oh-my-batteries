"""Launcher without a console window (pythonw run.pyw). Also the PyInstaller entry point."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from oh_my_batteries.app import main  # noqa: E402

main()
