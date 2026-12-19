"""Reproducible PyInstaller build with external Qt/Anaconda paths excluded."""
import os
import sys

bad = ("anaconda", "miniconda", "python315", "pyside", "qt\\bin", "qt6")
parts = os.environ.get("PATH", "").split(os.pathsep)
os.environ["PATH"] = os.pathsep.join(
    p for p in parts if p and not any(token in p.lower() for token in bad)
)

from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parent / "create_app_icon.py"))

from PyInstaller.__main__ import run

args = [
    "--noconfirm",
    "--clean",
    "--onedir",
    "--name", "Snow Rock 'n' Roll",
    "--icon", "assets/snow_rock_icon.ico",
    "--add-data", "Presets;Presets",
    "--add-data", "IRLibrary;IRLibrary",
    "--add-data", "AmpCatalog;AmpCatalog",
    "--add-data", "assets/snow_rock_icon.png;assets",
    "--collect-all", "rtmidi",
    "--hidden-import", "PySide6.QtCore",
    "--hidden-import", "PySide6.QtGui",
    "--hidden-import", "PySide6.QtWidgets",
    "--runtime-hook", "clean_qt_path.py",
]
if "--console" in sys.argv[1:]:
    args.append("--console")
else:
    args.append("--windowed")
args.append("main.py")
run(args)