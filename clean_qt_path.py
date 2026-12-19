"""Keep external Qt installations from shadowing the Qt DLLs bundled by PyInstaller."""
import os

_bad = ("anaconda", "miniconda", "pyside", "qt\\bin", "qt6")
_parts = os.environ.get("PATH", "").split(os.pathsep)
os.environ["PATH"] = os.pathsep.join(
    p for p in _parts if p and not any(token in p.lower() for token in _bad)
)
for _name in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "QML2_IMPORT_PATH", "QML_IMPORT_PATH"):
    os.environ.pop(_name, None)