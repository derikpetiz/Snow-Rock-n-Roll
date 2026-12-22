"""Interface desktop (Qt / PySide6) do Cube Baby Studio."""
from __future__ import annotations

import sys
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal, QSize
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QGroupBox, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QProgressBar,
    QPushButton, QSlider, QTabWidget, QVBoxLayout, QWidget,
)

from . import __version__
from . import presetfile as PF
from . import protocol as P
from . import ampcatalog as AC
from . import irfile as IR
from .client import BasePedal, CubeBabyClient, PedalError, PedalTimeout, SimulatedPedal, guess_port, list_ports

def ir_library_dir() -> Path:
    """Localiza os WAVs incluídos no pacote ou na árvore de desenvolvimento."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "IRLibrary"
    return Path(__file__).resolve().parent.parent / "IRLibrary"


def app_icon_path() -> Path:
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return root / "assets" / "snow_rock_icon.png"


AMP_IR_RECOMMENDATIONS = {
    "starter_01": "marshall_1960a_t75.wav",
    "starter_02": "marshall_1960a_t75.wav",
    "starter_03": "marshall_1960a_t75.wav",
    "starter_14": "mesa_rectifier_4x12.wav",
    "starter_15": "mesa_mark_4x12.wav",
    "catalog_061": "mesa_mark_4x12.wav",
    "starter_17": "brutal_4x12_v30.wav",
    "starter_18": "brutal_4x12_v30.wav",
    "starter_19": "brutal_4x12_v30.wav",
    "starter_09": "vox_ac30_bright.wav",
    "starter_28": "vox_ac30_bright.wav",
    "starter_24": "fender_champ_clean.wav",
    "starter_13": "orange_4x12.wav",
    "starter_20": "soldano_412b.wav",
}
AMP_IR_DEFAULT_SLOTS = {
    "starter_01": 1, "starter_02": 1, "starter_03": 1,
    "starter_15": 2, "catalog_061": 2, "starter_14": 3,
    "starter_17": 4, "starter_18": 4, "starter_19": 4,
    "starter_09": 5, "starter_28": 5,
    "starter_24": 6,
    "starter_13": 7, "starter_20": 8,
}
TOP100_BANDS = [
    "Guns N' Roses", "Metallica", "Nirvana", "Led Zeppelin", "AC/DC",
    "Black Sabbath", "Iron Maiden", "Van Halen", "Foo Fighters", "Green Day",
    "Red Hot Chili Peppers", "Linkin Park", "Audioslave", "The Rolling Stones", "Aerosmith",
]


STYLE = """
* { font-family: 'Segoe UI', 'Inter', sans-serif; font-size: 13px; }
QMainWindow, QWidget#root { background: #090b10; }
QWidget { color: #f2f0ed; }
QFrame#hero { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1c2028,stop:.55 #211019,stop:1 #101319); border: 1px solid #633044; border-radius: 18px; }
QFrame#connection, QFrame#previewCard { background: #151922; border: 1px solid #303744; border-radius: 14px; }
QLabel#brand { font-size: 27px; font-weight: 900; color: #fff7f1; letter-spacing: 1.5px; }
QLabel#tagline { color: #c3b8b7; font-size: 12px; }
QLabel#eyebrow { color: #f06a7e; font-size: 10px; font-weight: 900; letter-spacing: 2px; }
QLabel#sectionTitle { font-size: 19px; font-weight: 800; color: #fff7f1; }
QLabel#muted { color: #a6aab3; }
QTabWidget::pane { border: 1px solid #303744; border-radius: 13px; background: #11151c; top: -1px; }
QTabBar::tab { background: #151a22; padding: 12px 20px; color: #a8abb4; border: 1px solid #303744; border-bottom: 0; border-top-left-radius: 10px; border-top-right-radius: 10px; margin-right: 5px; font-weight: 700; }
QTabBar::tab:selected { color: #fff; background: #351522; border-color: #9e344e; }
QTabBar::tab:hover:!selected { background: #24202a; color: #f1d8d9; }
QGroupBox { background: #171c25; border: 1px solid #343b49; border-radius: 13px; margin-top: 16px; padding: 16px 14px 12px 14px; font-weight: 800; }
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 8px; color: #ed7182; }
QPushButton { background: #252c37; border: 1px solid #454d5a; border-radius: 9px; padding: 10px 15px; font-weight: 700; color: #f1f0ee; }
QPushButton:hover { background: #343d4b; border-color: #a94a60; }
QPushButton:pressed { background: #541c2d; border-color: #e35c74; }
QPushButton:focus { border: 2px solid #e35c74; }
QPushButton:disabled { color: #69707c; background: #171b22; border-color: #282e38; }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #a82948,stop:1 #68172f); border: 1px solid #e65e78; color: #fff; font-weight: 900; }
QPushButton#primary:hover { background: #c63a58; border-color: #ff8797; }
QPushButton#primary:pressed { background: #501226; }
QPushButton#slot { padding: 12px 30px; font-size: 14px; font-weight: 900; border-radius: 10px; }
QPushButton#slot:checked { background: #a82948; border: 2px solid #ff8395; color: #fff; }
QComboBox, QListWidget, QLineEdit { background: #0d1219; border: 1px solid #3b4554; border-radius: 9px; padding: 9px 11px; selection-background-color: #743047; }
QComboBox:hover, QLineEdit:hover { border-color: #a94a60; }
QComboBox QAbstractItemView { background: #171c25; selection-background-color: #743047; border: 1px solid #5b3040; }
QListWidget::item { padding: 12px 10px; border-radius: 8px; margin: 3px; }
QListWidget::item:selected { background: #351d2a; border: 1px solid #9e405a; color: #fff; }
QListWidget::item:hover:!selected { background: #202630; }
QSlider::groove:horizontal { height: 7px; background: #343c49; border-radius: 4px; }
QSlider::sub-page:horizontal { background: #c13a59; border-radius: 4px; }
QSlider::handle:horizontal { background: #f8e9e8; border: 2px solid #cb4563; width: 18px; margin: -6px 0; border-radius: 9px; }
QProgressBar { background: #252d38; border: 0; border-radius: 5px; height: 9px; text-align: center; }
QProgressBar::chunk { background: #d44b68; border-radius: 5px; }
QStatusBar { color: #b9b6b6; background: #0d1118; border-top: 1px solid #252c36; }
QLabel#previewName { font-size: 20px; font-weight: 900; color: #fff7f1; }
QLabel#previewImage { background: #0c1016; border: 1px dashed #674052; border-radius: 13px; color: #9a8f98; }
QCheckBox { spacing: 8px; color: #e5e2df; }
QCheckBox::indicator { width: 17px; height: 17px; }
QCheckBox::indicator:checked { background: #b42e4c; border: 1px solid #f0788e; border-radius: 4px; }
"""

BLOCKS = [
    ("Drive / Pré-amp", "#ff6b4a", [("type", "Tipo de pré-amp"), ("gain", "Gain"), ("tone", "Tom")], ("toneSection", "Bloco de tom ativo")),
    ("Delay", "#4a9eff", [("time", "Tempo"), ("feedback", "Feedback"), ("mix", "Mix")], ("delaySection", "Delay ativo")),
    ("Reverb", "#38c488", [("reverb", "Quantidade")], None),
    ("Modulação", "#c374ff", [("modulation", "Chorus / Phaser")], None),
    ("Gabinete (IR)", "#f2b84b", [("cabinet", "Cabinet / IR")], ("irSection", "IR ativa")),
    ("Saída", "#9aa4b2", [("volume", "Volume")], None),
]


def fmt_value(name: str, v: int) -> str:
    if name == "type":
        return next((f"{n}" for i, n, _ in P.PREAMP_TYPES if i == v), f"Tipo {v}")
    if name == "modulation":
        return P.modulation_label(v)
    if name == "cabinet":
        return P.cabinet_label(v)
    return f"{v} / {P.PARAM_MAX[name]}"


class Runner(QObject):
    """Executa chamadas bloqueantes ao pedal numa thread única (mantém a ordem) e devolve na UI."""
    _result = Signal(object, object, object)
    progress = Signal(int)

    def __init__(self) -> None:
        super().__init__()
        self._pool = ThreadPoolExecutor(max_workers=1)
        self._result.connect(lambda cb, res, err: cb(res, err) if cb else None)

    def submit(self, fn, cb=None) -> None:
        def run():
            try:
                res, err = fn(), None
            except Exception as exc:  # noqa: BLE001
                res, err = None, exc
            self._result.emit(cb, res, err)
        self._pool.submit(run)


class ParamRow(QWidget):
    changed = Signal(str, int)

    def __init__(self, name: str, label: str) -> None:
        super().__init__()
        self.name = name
        lay = QGridLayout(self); lay.setContentsMargins(0, 2, 0, 2)
        self.title = QLabel(label); self.title.setObjectName("muted")
        self.value_lbl = QLabel(); self.value_lbl.setAlignment(Qt.AlignRight)
        lay.addWidget(self.title, 0, 0); lay.addWidget(self.value_lbl, 0, 1)
        if name == "type":
            self.combo = QComboBox()
            for i, n, cat in P.PREAMP_TYPES:
                self.combo.addItem(f"{n}  ({cat})", i)
            self.combo.currentIndexChanged.connect(lambda _: self.changed.emit(self.name, self.combo.currentData()))
            lay.addWidget(self.combo, 1, 0, 1, 2)
            self.slider = None
            self.value_lbl.hide()
        else:
            self.combo = None
            self.slider = QSlider(Qt.Horizontal)
            self.slider.setRange(0, P.PARAM_MAX[name])
            self.slider.valueChanged.connect(self._on_slider)
            lay.addWidget(self.slider, 1, 0, 1, 2)
            self.value_lbl.setText(fmt_value(name, 0))

    def _on_slider(self, v: int) -> None:
        self.value_lbl.setText(fmt_value(self.name, v))
        self.changed.emit(self.name, v)

    def set_value(self, v: int) -> None:
        w = self.combo or self.slider
        w.blockSignals(True)
        if self.combo:
            self.combo.setCurrentIndex(max(0, self.combo.findData(v)))
        else:
            self.slider.setValue(v)
            self.value_lbl.setText(fmt_value(self.name, v))
        w.blockSignals(False)


class PedalTab(QWidget):
    def __init__(self, win: "MainWindow") -> None:
        super().__init__()
        self.win = win
        self.slot = "A"
        self.params = {s: P.empty_params() for s in P.SLOT_IDS}
        self.rows: dict[str, ParamRow] = {}
        self.toggles: dict[str, QCheckBox] = {}
        self._timers: dict[str, QTimer] = {}

        root = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.slot_btns = {}
        for s in P.SLOT_IDS:
            b = QPushButton(f"Preset {s}"); b.setObjectName("slot"); b.setCheckable(True)
            b.clicked.connect(lambda _=False, s=s: self.select_slot(s))
            self.slot_btns[s] = b; bar.addWidget(b)
        self.slot_btns["A"].setChecked(True)
        bar.addStretch()
        self.btn_read = QPushButton("↧  Ler A/B/C"); self.btn_read.setToolTip("Lê os três presets que já estão na Cube Baby."); self.btn_read.clicked.connect(self.read_from_pedal)
        self.btn_import = QPushButton("＋  Importar preset"); self.btn_import.clicked.connect(self.import_file)
        self.btn_export = QPushButton("⇧  Exportar slot"); self.btn_export.clicked.connect(self.export_slot)
        self.btn_lib = QPushButton("★  Salvar preset"); self.btn_lib.clicked.connect(self.save_to_library)
        self.btn_write = QPushButton("●  Gravar no pedal")
        self.btn_write.setEnabled(False)
        self.btn_write.setToolTip("Faz backup do banco A/B/C, grava somente o slot selecionado e confere a leitura.")
        self.btn_write.clicked.connect(self.write_to_pedal)
        for b in (self.btn_read, self.btn_import, self.btn_export, self.btn_lib, self.btn_write):
            bar.addWidget(b)
        root.addLayout(bar)

        grid = QGridLayout(); grid.setSpacing(12)
        for i, (title, color, knobs, toggle) in enumerate(BLOCKS):
            box = QGroupBox(title)
            box.setStyleSheet(f"QGroupBox::title {{ color: {color}; }}")
            v = QVBoxLayout(box)
            for name, label in knobs:
                row = ParamRow(name, label); row.changed.connect(self.on_param)
                self.rows[name] = row; v.addWidget(row)
            if toggle:
                cb = QCheckBox(toggle[1])
                cb.toggled.connect(lambda on, n=toggle[0]: self.on_param(n, int(on)))
                self.toggles[toggle[0]] = cb; v.addWidget(cb)
            v.addStretch()
            grid.addWidget(box, i // 3, i % 3)
        root.addLayout(grid, 1)
        self.refresh_widgets()

    # ---- estado ------------------------------------------------------------------
    def select_slot(self, s: str) -> None:
        self.slot = s
        for k, b in self.slot_btns.items():
            b.setChecked(k == s)
        self.refresh_widgets()

    def refresh_widgets(self) -> None:
        p = self.params[self.slot]
        for n, row in self.rows.items():
            row.set_value(p[n])
        for n, cb in self.toggles.items():
            cb.blockSignals(True); cb.setChecked(bool(p[n])); cb.blockSignals(False)

    def set_enabled_pedal(self, on: bool) -> None:
        self.btn_read.setEnabled(on)
        self.btn_write.setEnabled(on)

    def on_param(self, name: str, value: int) -> None:
        # Os controles são editados localmente; a gravação física ocorre somente ao clicar no botão.
        self.params[self.slot][name] = int(value)
        self.win.status("Alteração no editor. Clique em Gravar no pedal para salvar este slot.")

    def _flush(self, slot: str, name: str) -> None:
        pedal = self.win.pedal
        if not pedal or not pedal.connected:
            return
        value = self.params[slot][name]
        self.win.runner.submit(
            lambda: pedal.write_live_param(slot, name, value),
            lambda ok, err: self.win.status(f"Falha ao gravar {name}: {err}") if err else None)

    # ---- ações -------------------------------------------------------------------
    def read_from_pedal(self) -> None:
        if not self.win.require_pedal():
            return
        self.win.busy("Lendo presets do pedal...")
        def done(bank, err):
            self.win.idle()
            if err:
                self.win.status(str(err)); return
            self.params = {s: P.clamp_params(bank[s]) for s in P.SLOT_IDS}
            self.refresh_widgets()
            self.win.status("Presets lidos do pedal.")
        self.win.runner.submit(self.win.pedal.read_bank, done)

    def write_to_pedal(self) -> None:
        if not self.win.require_pedal():
            return
        slot = self.slot
        params = dict(self.params[slot])
        answer = QMessageBox.question(
            self, "Confirmar gravação",
            f"Gravar o preset no slot {slot} da Cube Baby?\n\n"
            "O programa fará um backup do banco A/B/C antes de gravar, "
            "preservará os outros dois slots e fará uma leitura de conferência. "
            "Se IR ativa estiver marcada, carregará o Cabinet selecionado na RAM do DSP e conferirá os dados antes de salvar.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        self.win.busy(f"Fazendo backup e gravando o slot {slot}...")
        pedal = self.win.pedal

        def task():
            if not pedal or not pedal.connected:
                raise PedalError("O pedal foi desconectado.")
            try:
                raw = pedal.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
            except PedalTimeout as exc:
                raise PedalTimeout("Timeout ao fazer o backup inicial do banco A/B/C, antes de qualquer gravação.") from exc
            if len(raw) != P.PRESET_BANK_BYTES:
                raise PedalError("Não foi possível criar o backup integral do banco A/B/C.")
            backup_dir = Path.home() / "Documents" / "Snow Rock 'n' Roll" / "Backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup_path = backup_dir / f"CubeBaby-bank-before-slot-{slot}-{stamp}.bin"
            backup_path.write_bytes(raw)
            verified_bank = pedal.write_all_params(
                slot, params,
                progress=lambda value: self.win.runner.progress.emit(value),
            )
            return verified_bank, backup_path

        def done(result, err):
            self.win.idle()
            if err:
                self.win.status(f"Falha ao gravar o slot {slot}: {err}")
                QMessageBox.warning(self, "Gravação não confirmada", str(err))
                return
            bank, backup_path = result
            self.params = {s: P.clamp_params(bank[s]) for s in P.SLOT_IDS}
            self.refresh_widgets()
            self.win.status(
                f"Preset gravado e conferido no slot {slot}. Backup: {backup_path}"
            )
            QMessageBox.information(
                self, "Gravação concluída",
                f"O preset do slot {slot} foi gravado e conferido pela leitura do pedal.\n\n"
                f"Backup do banco A/B/C:\n{backup_path}",
            )

        self.win.runner.submit(task, done)

    def apply_params(self, name: str, params: dict) -> None:
        """Carrega um preset somente no editor local; não escreve no hardware."""
        self.params[self.slot] = P.clamp_params(params)
        self.refresh_widgets()
        self.win.status(
            f'"{name}" carregado no editor do slot {self.slot}. '
            "Nenhuma gravação foi enviada ao pedal."
        )

    def import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Importar preset", str(Path.home()), "Presets (*.json);;Todos (*)")
        if not path:
            return
        try:
            presets, warns = PF.load_file(path)
            if not presets:
                raise ValueError("O arquivo não tinha nenhum preset.")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Importar", str(exc)); return
        for extra in presets[1:]:
            PF.library_add(extra["name"], extra["params"])
        if len(presets) > 1:
            self.win.library.reload()
            self.win.status(f"O arquivo tinha {len(presets)} presets; os outros foram para a biblioteca.")
        self.apply_params(presets[0]["name"], presets[0]["params"])
        if warns:
            self.win.status(self.win.statusBar().currentMessage() + " — " + " ".join(warns))

    def export_slot(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Exportar slot", str(Path.home() / f"cube-baby-slot-{self.slot}.json"), "Preset (*.json)")
        if path:
            PF.save_file(path, f"CUBE Baby - Slot {self.slot}", self.params[self.slot])
            self.win.status(f"Slot {self.slot} exportado.")

    def save_to_library(self) -> None:
        name, ok = QInputDialog.getText(self, "Biblioteca", "Nome do preset:", text=f"Slot {self.slot} - {datetime.now():%d/%m/%Y}")
        if ok and name.strip():
            PF.library_add(name.strip(), self.params[self.slot])
            self.win.library.reload()
            self.win.status(f'Preset "{name.strip()}" salvo na biblioteca.')


class LibraryTab(QWidget):
    def __init__(self, win: "MainWindow") -> None:
        super().__init__()
        self.win = win
        lay = QVBoxLayout(self)
        filter_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar por banda, música, solo ou estilo...")
        self.search.textChanged.connect(self.filter_items)
        self.scope = QComboBox()
        self.scope.addItems(["Toda a biblioteca", "Top 100 Rock"])
        self.scope.setCurrentIndex(1)
        self.scope.setToolTip("Mostra toda a biblioteca ou somente a curadoria Top 100 Rock.")
        self.scope.currentIndexChanged.connect(self.filter_items)
        self.band_filter = QComboBox()
        self.band_filter.addItem("Todas as bandas", "")
        for band in TOP100_BANDS:
            self.band_filter.addItem(band, band)
        self.band_filter.setToolTip("Filtra os presets pela banda escolhida.")
        self.band_filter.currentIndexChanged.connect(self.filter_items)
        filter_row.addWidget(self.search, 3)
        filter_row.addWidget(self.band_filter, 2)
        filter_row.addWidget(self.scope, 1)
        lay.addLayout(filter_row)
        self.listw = QListWidget()
        self.listw.itemDoubleClicked.connect(lambda _: self.load_selected())
        lay.addWidget(self.listw, 1)
        row = QHBoxLayout()
        row.addWidget(QLabel("Destino na Cube Baby:"))
        self.target_slot = QComboBox()
        self.target_slot.addItems(list(P.SLOT_IDS))
        self.target_slot.setCurrentText("A")
        row.addWidget(self.target_slot)
        for text, fn, primary in (
            ("Preparar no slot escolhido", self.load_selected, True),
            ("Importar arquivos...", self.import_files, False),
            ("Exportar...", self.export_selected, False),
            ("Excluir", self.delete_selected, False),
            ("Abrir pasta", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(PF.library_dir()))), False),
        ):
            b = QPushButton(text); b.clicked.connect(fn)
            if primary:
                b.setObjectName("primary")
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        self.reload()

    def reload(self) -> None:
        self.listw.clear()
        for path, name, p in PF.library_list():
            it = QListWidgetItem(f"{name}\n{P.PREAMP_TYPES[p['type']][1]} · gain {p['gain']} · IR {p['cabinet']} · vol {p['volume']}")
            it.setData(Qt.UserRole, (str(path), name, p))
            self.listw.addItem(it)
        self.filter_items()

    def filter_items(self, *_args) -> None:
        term = self.search.text().casefold().strip()
        only_top = self.scope.currentIndex() == 1
        selected_band = str(self.band_filter.currentData() or "").casefold()
        for index in range(self.listw.count()):
            item = self.listw.item(index)
            data = item.data(Qt.UserRole) or ("", "", {})
            name = str(data[1])
            matches_text = term in name.casefold()
            matches_scope = (not only_top) or name.startswith("TOP ")
            matches_band = (not selected_band) or selected_band in name.casefold()
            item.setHidden(not (matches_text and matches_scope and matches_band))

    def _current(self):
        it = self.listw.currentItem()
        return it.data(Qt.UserRole) if it else None

    def load_selected(self) -> None:
        cur = self._current()
        if cur:
            target = self.target_slot.currentText()
            self.win.pedal_tab.select_slot(target)
            self.win.pedal_tab.apply_params(cur[1], cur[2])
            self.win.tabs.setCurrentIndex(0)
            self.win.status(f'"{cur[1]}" preparado no slot {target}. Clique em Gravar no pedal para salvar.')

    def import_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Importar presets", str(Path.home()), "Presets (*.json)")
        n = 0
        for p in paths:
            try:
                presets, _ = PF.load_file(p)
                for pr in presets:
                    PF.library_add(pr["name"], pr["params"]); n += 1
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "Importar", f"{Path(p).name}: {exc}")
        self.reload(); self.win.status(f"{n} preset(s) importado(s).")

    def export_selected(self) -> None:
        cur = self._current()
        if not cur:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exportar", str(Path.home() / f"{cur[1]}.json"), "Preset (*.json)")
        if path:
            PF.save_file(path, cur[1], cur[2])

    def delete_selected(self) -> None:
        cur = self._current()
        if cur and QMessageBox.question(self, "Excluir", f'Excluir "{cur[1]}" da biblioteca?') == QMessageBox.Yes:
            Path(cur[0]).unlink(missing_ok=True); self.reload()


class AmplifierTab(QWidget):
    """Catálogo de amplificadores e fluxo separado de instalação de IRs (slots 1–8)."""
    def __init__(self, win: "MainWindow") -> None:
        super().__init__()
        self.win = win
        lay = QVBoxLayout(self)
        heading = QHBoxLayout()
        title_col = QVBoxLayout()
        eyebrow = QLabel("TONE COLLECTION  /  PERSONAL AMP LIBRARY"); eyebrow.setObjectName("eyebrow")
        title = QLabel("Amplificadores"); title.setObjectName("sectionTitle")
        note = QLabel("Escolha um amplificador como referência sonora, associe uma resposta de caixa (IR) e instale essa IR em uma das 8 posições. Amplificadores não são gravados nos presets A/B/C.")
        note.setObjectName("muted"); note.setWordWrap(True)
        title_col.addWidget(eyebrow); title_col.addWidget(title); title_col.addWidget(note)
        heading.addLayout(title_col); heading.addStretch()
        lay.addLayout(heading)

        content = QHBoxLayout()
        list_panel = QVBoxLayout()
        self.search_amp = QLineEdit()
        self.search_amp.setPlaceholderText("Buscar amplificador por marca ou modelo...")
        self.search_amp.textChanged.connect(self.filter_list)
        self.search_amp.setToolTip("Pesquise por fabricante, modelo ou família de amplificador.")
        list_panel.addWidget(self.search_amp)
        catalog_for_filters = AC.load_catalog()
        brands = sorted({str(x.get("brand") or str(x.get("name", "")).split(" ")[0]) for x in catalog_for_filters if x.get("brand") or x.get("name")})
        self.brand_filter = QComboBox()
        self.brand_filter.addItem("Todas as marcas", "")
        for brand_name in brands:
            self.brand_filter.addItem(brand_name, brand_name)
        self.brand_filter.setToolTip("Filtre a galeria por fabricante.")
        self.brand_filter.currentIndexChanged.connect(lambda _=0: self.filter_list(self.search_amp.text()))
        list_panel.addWidget(self.brand_filter)
        self.type_filter = QComboBox()
        self.type_filter.addItem("Todas as famílias", None)
        for type_id, type_name, category in P.PREAMP_TYPES:
            self.type_filter.addItem(f"{type_name} · {category}", type_id)
        self.type_filter.setToolTip("Filtre pelo tipo de pré-amplificador de referência.")
        self.type_filter.currentIndexChanged.connect(lambda _=0: self.filter_list(self.search_amp.text()))
        list_panel.addWidget(self.type_filter)
        self.listw = QListWidget()
        self.listw.setMinimumWidth(330)
        self.listw.setIconSize(QSize(84, 64))
        self.listw.currentItemChanged.connect(self.show_selected)
        list_panel.addWidget(self.listw, 1)
        content.addLayout(list_panel, 3)

        self.preview_card = QFrame(); self.preview_card.setObjectName("previewCard")
        preview = QVBoxLayout(self.preview_card); preview.setContentsMargins(18, 18, 18, 18); preview.setSpacing(10)
        self.preview_image = QLabel("SELECIONE UM AMPLIFICADOR")
        self.preview_image.setObjectName("previewImage")
        self.preview_image.setAlignment(Qt.AlignCenter)
        self.preview_image.setMinimumSize(300, 220); self.preview_image.setMaximumHeight(300)
        self.preview_image.setScaledContents(False)
        self.preview_name = QLabel("Sua coleção de timbres"); self.preview_name.setObjectName("previewName")
        self.preview_model = QLabel("As fotos cadastradas aparecem aqui."); self.preview_model.setObjectName("muted")
        self.preview_model.setWordWrap(True)
        self.preview_note = QLabel("Catálogo de referência: o amplificador orienta a escolha da caixa/IR. Não é um modelo instalado na pedaleira.")
        self.preview_note.setObjectName("muted"); self.preview_note.setWordWrap(True)
        preview.addWidget(self.preview_image, 1)
        preview.addWidget(self.preview_name)
        preview.addWidget(self.preview_model)
        preview.addStretch()
        preview.addWidget(self.preview_note)
        content.addWidget(self.preview_card, 4)
        lay.addLayout(content, 1)

        row = QHBoxLayout()
        self.btn_add = QPushButton("＋  Adicionar amplificador")
        self.btn_add.setObjectName("primary"); self.btn_add.clicked.connect(self.add_item)
        self.btn_delete = QPushButton("Excluir selecionado"); self.btn_delete.clicked.connect(self.delete_item)
        self.btn_folder = QPushButton("Abrir pasta")
        self.btn_folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(AC.catalog_dir()))))
        row.addWidget(self.btn_add); row.addWidget(self.btn_delete); row.addWidget(self.btn_folder)
        row.addStretch()
        lay.addLayout(row)

        ir_box = QGroupBox("BIBLIOTECA DE IRs + DESTINO NA CUBE BABY")
        ir_layout = QVBoxLayout(ir_box)
        self.ir_recommendation = QLabel("Selecione um amplificador para ver a IR de gabinete recomendada.")
        self.ir_recommendation.setObjectName("muted")
        self.ir_recommendation.setWordWrap(True)
        ir_layout.addWidget(self.ir_recommendation)
        ir_row = QHBoxLayout()
        self.ir_library_combo = QComboBox()
        self.ir_library_combo.setMinimumWidth(300)
        self.ir_library_entries = self.load_ir_library()
        for entry in self.ir_library_entries:
            self.ir_library_combo.addItem(entry.get("name", entry["file"]), entry["file"])
        ir_row.addWidget(QLabel("Biblioteca de IRs (8 + Top 100):"))
        ir_row.addWidget(self.ir_library_combo, 2)
        self.btn_ir_use_library = QPushButton("Usar IR selecionada")
        self.btn_ir_use_library.setObjectName("primary")
        self.btn_ir_use_library.clicked.connect(self.select_library_ir)
        ir_row.addWidget(self.btn_ir_use_library)
        ir_row.addWidget(QLabel("Destino:"))
        self.ir_slot = QComboBox()
        for n in range(1, 9):
            self.ir_slot.addItem(f"IR {n}", n-1)
        self.ir_slot.currentIndexChanged.connect(self.save_ir_choice)
        ir_row.addWidget(self.ir_slot)
        ir_layout.addLayout(ir_row)
        action_row = QHBoxLayout()
        self.btn_ir_open = QPushButton("Importar WAV externo...")
        self.btn_ir_open.clicked.connect(self.open_ir_wav)
        action_row.addWidget(self.btn_ir_open)
        self.btn_ir_write = QPushButton("Gravar IR no pedal")
        self.btn_ir_write.setObjectName("primary")
        self.btn_ir_write.setEnabled(False)
        self.btn_ir_write.setToolTip("Grava a IR selecionada no slot IR 1–8 após confirmação e backup.")
        self.btn_ir_write.clicked.connect(self.write_selected_ir)
        action_row.addWidget(self.btn_ir_write)
        action_row.addStretch()
        ir_layout.addLayout(action_row)
        lay.addWidget(ir_box)
        self.ir_file_path = None
        self.ir_file_label = QLabel("Biblioteca com 8 IRs incluídas e 100 IRs adicionais locais. Escolha um WAV, confirme o destino IR 1–8 e grave somente após revisar.")
        self.ir_file_label.setObjectName("muted")
        self.ir_file_label.setWordWrap(True)
        lay.addWidget(self.ir_file_label)
        self.reload()

    def load_ir_library(self) -> list[dict]:
        valid: list[dict] = []
        sources = [
            (ir_library_dir(), ir_library_dir() / "library.json", "Incluída no aplicativo"),
            (Path.home() / "Documents" / "Snow Rock 'n' Roll" / "IRs" / "Top100",
             Path.home() / "Documents" / "Snow Rock 'n' Roll" / "IRs" / "Top100" / "library.json",
             "Top 100 IRs · biblioteca local"),
        ]
        for root, manifest, origin in sources:
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    data = data.get("items", [])
                for entry in data:
                    wav = root / entry["file"]
                    if wav.is_file():
                        item = dict(entry)
                        item["path"] = str(wav)
                        item["origin"] = origin
                        valid.append(item)
            except FileNotFoundError:
                continue
            except Exception as exc:  # noqa: BLE001
                self.win.status(f"Biblioteca de IRs ({origin}) não carregada: {exc}")
        return valid

    def select_library_ir(self) -> None:
        filename = self.ir_library_combo.currentData()
        if not filename:
            QMessageBox.information(self, "Biblioteca de IRs", "Nenhum arquivo WAV foi encontrado na biblioteca incluída.")
            return
        entry = next((x for x in self.ir_library_entries if x.get("file") == filename), {})
        path = Path(entry.get("path") or (ir_library_dir() / filename))
        try:
            _samples, source_rate, channels = IR.decode_wav(path)
            sector_size = IR.SECTOR_SIZE
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "IR da biblioteca inválida", str(exc))
            return
        self.ir_file_path = path
        self.ir_file_label.setText(
            f"IR pronta: {entry.get('name', path.name)} • origem {source_rate:,} Hz / {channels} canal(is) • "
            f"convertida para 48 kHz mono • 512 amostras • {sector_size:,} bytes. "
            f"{entry.get('note', '')}"
        )
        self.btn_ir_write.setEnabled(True)
        self.win.status(f"IR da biblioteca carregada: {path.name}. Ainda não foi enviada ao pedal.")

    def show_selected(self, current, _previous=None) -> None:
        if not current:
            self.preview_image.setPixmap(QPixmap())
            self.preview_image.setText("SELECIONE UM AMPLIFICADOR")
            self.preview_name.setText("Sua coleção de timbres")
            self.preview_model.setText("As fotos cadastradas aparecem aqui.")
            self.ir_file_path = None
            self.btn_ir_write.setEnabled(False)
            self.ir_file_label.setText("Nenhuma IR selecionada. Escolha um amplificador ou selecione um WAV.")
            self.ir_recommendation.setText("Selecione um amplificador para ver a IR recomendada e escolher o destino IR 1–8.")
            return
        item = current.data(Qt.UserRole)
        image = AC.image_for(item)
        self.preview_image.setPixmap(QPixmap())
        if image:
            pix = QPixmap(str(image))
            if not pix.isNull():
                self.preview_image.setPixmap(pix.scaled(520, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                self.preview_image.setText("")
        else:
            self.preview_image.setText("SEM FOTO CADASTRADA")
        self.preview_name.setText(item.get("name", "Amplificador"))
        details = item.get("description", "")
        photo_note = item.get("image_note", "")
        self.preview_model.setText(f"{details}\n{photo_note}")
        self.preview_note.setText("Biblioteca de consulta: o amplificador não é gravado nos presets A/B/C. Use o modelo para escolher uma IR de caixa e instalar em um dos 8 slots IR.")
        self.ir_slot.blockSignals(True)
        self.ir_slot.setCurrentIndex(max(0, min(7, int(item.get("ir_slot", 1))-1)))
        self.ir_slot.blockSignals(False)
        recommended_file = AMP_IR_RECOMMENDATIONS.get(item.get("id"))
        selected_entry = next((x for x in self.ir_library_entries if x.get("file") == recommended_file), None)
        exact_match = selected_entry is not None
        if selected_entry is None:
            text = " ".join(str(item.get(k, "")) for k in ("brand", "name", "model", "suggested_cabinet")).casefold()
            groups = [
                (("mesa", "rectifier", "evm"), ("Brohymn Mesa 24 impulses", "Rectifier_Setup_da_impact")),
                (("fender", "jensen"), ("Fender Champ",)),
                (("vox", "alnico blue", "greenback"), ("AC30_bright_channel", "AC30_Custom_4x12_bright", "Vox_Gtr_Setup_the_big_bang")),
                (("orange",), ("Orange Custom 4x12", "Orange_Gtr_Setup_the_big_bang")),
                (("soldano", "peavey", "5150", "engl", "bogner", "high gain"), ("Soldano 412B", "Brohymn Mesa 24 impulses")),
                (("marshall", "celestion", "jcm", "plexi"), ("Marshall 1960A T75 SM57", "JCM900-blue-jubilee_GK2009", "Vintage_Marshall_setup_da_impact")),
                (("london city", "hiwatt"), ("londoncity_punk-cab_brilliant", "londoncity_punk-cab_normal")),
                (("roland", "clean", "jazz chorus"), ("Fender Champ",)),
            ]
            preferred = next((names for keys, names in groups if any(k in text for k in keys)), ("Marshall 1960A T75 SM57", "Brohymn Mesa 24 impulses"))
            selected_entry = next((x for group in preferred for x in self.ir_library_entries if group.casefold() in str(x.get("cabinet_group", x.get("name", ""))).casefold()), None)
        if selected_entry:
            recommended_file = selected_entry.get("file")
            idx = self.ir_library_combo.findData(recommended_file)
            if idx >= 0:
                self.ir_library_combo.setCurrentIndex(idx)
                self.select_library_ir()
            destination = AMP_IR_DEFAULT_SLOTS.get(item.get("id"), int(item.get("ir_slot", 1)))
            self.ir_slot.blockSignals(True)
            self.ir_slot.setCurrentIndex(max(0, min(7, destination - 1)))
            self.ir_slot.blockSignals(False)
            confidence = "Captura específica / recomendação cadastrada" if exact_match else "Sugestão aproximada por marca e tipo de gabinete"
            self.ir_recommendation.setText(
                f"{confidence}: {selected_entry['name']}\n{selected_entry.get('note', '')}\n"
                f"Destino sugerido: IR {destination}. Você pode mudar o destino antes de gravar. A/B/C não serão alterados."
            )
        else:
            self.ir_file_path = None
            self.btn_ir_write.setEnabled(False)
            self.ir_file_label.setText("Nenhuma IR carregada. Escolha um WAV antes de gravar.")
            self.ir_recommendation.setText(
                "Não foi possível identificar uma IR compatível automaticamente. " +
                item.get("suggested_cabinet", "Escolha manualmente uma IR da biblioteca.") +
                "\nA gravação ficará desativada até você escolher um WAV. Os slots A/B/C não serão alterados."
            )

    def filter_list(self, query: str | None = None) -> None:
        term = (self.search_amp.text() if query is None else query).casefold().strip()
        selected_brand = str(self.brand_filter.currentData() or "").casefold()
        selected_type = self.type_filter.currentData()
        visible_rows = []
        for index in range(self.listw.count()):
            item = self.listw.item(index)
            data = item.data(Qt.UserRole) or {}
            name = str(data.get("name", ""))
            brand = str(data.get("brand") or name.split(" ")[0] if name else "").casefold()
            haystack = (name + " " + str(data.get("model", "")) + " " + brand).casefold()
            try:
                amp_type = int(data.get("preamp_type", -1))
            except (TypeError, ValueError):
                amp_type = -1
            matches_text = term in haystack
            matches_brand = (not selected_brand) or brand == selected_brand
            matches_type = (selected_type is None) or amp_type == int(selected_type)
            hidden = not (matches_text and matches_brand and matches_type)
            item.setHidden(hidden)
            if not hidden:
                visible_rows.append(index)
        current = self.listw.currentItem()
        if not visible_rows:
            if current is not None:
                self.listw.setCurrentItem(None)
            else:
                self.show_selected(None)
        elif current is None or current.isHidden():
            self.listw.setCurrentRow(visible_rows[0])

    def reload(self) -> None:
        self.listw.clear()
        for item in AC.load_catalog():
            label = str(item.get('name', 'Amplificador'))
            image = AC.image_for(item)
            it = QListWidgetItem(label)
            if image:
                pix = QPixmap(str(image))
                if not pix.isNull():
                    it.setIcon(QIcon(pix.scaled(84, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
            else:
                it.setText("▧  " + label + "  ·  sem foto")
            it.setData(Qt.UserRole, item)
            self.listw.addItem(it)
        self.filter_list(self.search_amp.text())
        if self.listw.count():
            self.listw.setCurrentRow(0)
        else:
            self.show_selected(None)

    def _selected_amp(self):
        it = self.listw.currentItem()
        return it.data(Qt.UserRole) if it else None

    def save_ir_choice(self, index: int) -> None:
        item = self._selected_amp()
        if not item:
            return
        item["ir_slot"] = int(self.ir_slot.currentData()) + 1
        AC.save_catalog([item if x.get("id")==item.get("id") else x for x in AC.load_catalog()])
        self.win.status(f"Cabinet / IR {item['ir_slot']} associado a {item.get('name')} no catálogo.")

    def open_ir_wav(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar IR em WAV", str(Path.home()), "WAV (*.wav)")
        if not path:
            return
        try:
            _samples, source_rate, channels = IR.decode_wav(path)
            sector_size = IR.SECTOR_SIZE
        except Exception as exc:
            QMessageBox.warning(self, "IR inválido", str(exc)); return
        self.ir_file_path = Path(path)
        self.ir_file_label.setText(f"IR pronta: {self.ir_file_path.name} • origem {source_rate:,} Hz / {channels} canal(is) • convertida para 48 kHz mono • 512 amostras • {sector_size:,} bytes.")
        self.btn_ir_write.setEnabled(True)
        self.win.status("IR preparada. Ainda não foi enviada ao pedal.")

    def write_selected_ir(self) -> None:
        if not self.ir_file_path:
            QMessageBox.information(self, 'Importar IR', 'Antes de gravar, clique em Importar WAV de IR... e selecione um arquivo WAV de resposta de gabinete.')
            self.win.status('Aguardando a seleção de um arquivo WAV de IR.')
            return
        if not self.ir_file_path.is_file():
            QMessageBox.warning(self, 'Arquivo não encontrado', 'O WAV selecionado não está mais disponível. Importe o arquivo novamente.')
            self.ir_file_path = None
            self.ir_file_label.setText('Nenhuma IR selecionada. Importe um WAV de caixa/speaker.')
            return
        if not self.win.require_pedal():
            return
        pedal = self.win.pedal
        if not isinstance(pedal, CubeBabyClient):
            QMessageBox.information(self, "IR", "A gravação exige conexão MIDI real; modo simulado não grava IR.")
            return
        slot_index = int(self.ir_slot.currentData())
        try:
            sector = IR.build_ir_sector(self.ir_file_path, slot_index=slot_index)
        except Exception as exc:
            QMessageBox.warning(self, "IR inválida", str(exc)); return
        answer = QMessageBox.question(
            self, "Confirmar gravação de IR",
            f"Gravar '{self.ir_file_path.name}' no Cabinet / IR {slot_index+1}? Isso substituirá somente essa posição. Será feito backup antes da gravação e leitura integral de conferência.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        self.btn_ir_write.setEnabled(False)
        self.win.busy(f"Fazendo backup e gravando Cabinet / IR {slot_index+1}...")
        def done(result, err):
            self.win.idle(); self.btn_ir_write.setEnabled(True)
            if err:
                self.win.status(f"IR não confirmada: {err}")
                QMessageBox.warning(self, "Gravação não confirmada", str(err)); return
            self.win.status(f"IR {slot_index+1} gravada e conferida. Backup: {result}")
            QMessageBox.information(self, "IR gravada", f"IR {slot_index+1} gravada e conferida por leitura.\n\nBackup anterior:\n{result}\n\nNo preset A/B/C, selecione Cabinet {slot_index+1}, marque IR ativa e grave o preset. Ao gravar, o Snow Rock 'n' Roll transfere a IR para a RAM do DSP e verifica a leitura. A/B/C não são alterados pela instalação da IR.")
        self.win.runner.submit(lambda: pedal.write_ir_slot(slot_index, sector, progress=lambda value: self.win.runner.progress.emit(value)), done)

    def add_item(self) -> None:
        name, ok = QInputDialog.getText(self, "Adicionar amplificador", "Nome do amplificador:")
        if not ok or not name.strip():
            return
        image, _ = QFileDialog.getOpenFileName(
            self, "Escolher foto do amplificador (obrigatória)", str(Path.home()),
            "Imagens (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if not image:
            QMessageBox.information(self, "Foto necessária", "Escolha uma foto para cadastrar o amplificador no catálogo.")
            return
        AC.add_amp(name.strip(), 0, image)
        self.reload()
        self.win.status(f'"{name.strip()}" e sua foto foram salvos na biblioteca de amplificadores. A associação é apenas informativa; não altera os presets A/B/C.')

    def delete_item(self) -> None:
        it = self.listw.currentItem()
        if not it:
            return
        item = it.data(Qt.UserRole)
        if QMessageBox.question(self, "Excluir amplificador", f'Excluir "{item.get("name")}" e sua foto do catálogo?') == QMessageBox.Yes:
            AC.delete_amp(item.get("id", ""))
            self.reload()
            self.win.status("Item removido do catálogo local.")



class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"Snow Rock ’n’ Roll  |  v{__version__}")
        self.resize(1280, 860)
        self.setMinimumSize(1020, 700)
        self.setWindowIcon(QIcon(str(app_icon_path())))
        self.pedal: BasePedal | None = None
        self.runner = Runner()

        root = QWidget(); root.setObjectName("root"); self.setCentralWidget(root)
        lay = QVBoxLayout(root); lay.setContentsMargins(20, 18, 20, 14); lay.setSpacing(14)

        hero = QFrame(); hero.setObjectName("hero")
        hero_lay = QHBoxLayout(hero); hero_lay.setContentsMargins(20, 15, 20, 15)
        logo = QLabel(); logo.setFixedSize(78, 78)
        logo_pix = QPixmap(str(app_icon_path()))
        if not logo_pix.isNull(): logo.setPixmap(logo_pix.scaled(76, 76, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        hero_lay.addWidget(logo)
        brand_col = QVBoxLayout()
        eyebrow = QLabel("ROCK GUITAR PRESET STUDIO  /  CUVAVE EDITION"); eyebrow.setObjectName("eyebrow")
        brand = QLabel("SNOW ROCK ’N’ ROLL"); brand.setObjectName("brand")
        tagline = QLabel("Top 100 de riffs e solos  •  Presets A/B/C  •  8 IRs de gabinete"); tagline.setObjectName("tagline")
        brand_col.addWidget(eyebrow); brand_col.addWidget(brand); brand_col.addWidget(tagline)
        hero_lay.addLayout(brand_col); hero_lay.addStretch()
        version = QLabel(f"VERSÃO  {__version__}"); version.setObjectName("eyebrow")
        hero_lay.addWidget(version, 0, Qt.AlignVCenter)
        lay.addWidget(hero)

        connection_frame = QFrame(); connection_frame.setObjectName("connection")
        conn = QHBoxLayout(connection_frame); conn.setContentsMargins(14, 10, 14, 10); conn.setSpacing(8)
        self.cb_in, self.cb_out = QComboBox(), QComboBox()
        for c in (self.cb_in, self.cb_out):
            c.setMinimumWidth(190)
        self.btn_refresh = QPushButton("↻  Atualizar MIDI"); self.btn_refresh.clicked.connect(self.refresh_ports)
        self.btn_connect = QPushButton("Conectar Cube Baby"); self.btn_connect.setObjectName("primary"); self.btn_connect.clicked.connect(self.toggle_connection)
        self.btn_sim = QPushButton("◌  Testar sem pedal"); self.btn_sim.clicked.connect(self.start_simulated)
        self.lbl_state = QLabel("● desconectado"); self.lbl_state.setStyleSheet("color:#8b93a1")
        for w in (QLabel("Entrada"), self.cb_in, QLabel("Saída"), self.cb_out, self.btn_refresh, self.btn_connect, self.btn_sim):
            conn.addWidget(w)
        conn.addStretch(); conn.addWidget(self.lbl_state)
        lay.addWidget(connection_frame)

        self.tabs = QTabWidget()
        self.pedal_tab = PedalTab(self)
        self.library = LibraryTab(self)
        self.tabs.addTab(self.pedal_tab, "🎛  Pedal")
        self.tabs.addTab(self.library, "🎸  Músicas / Top 100")
        self.amplifiers = AmplifierTab(self)
        self.tabs.addTab(self.amplifiers, "🔊  Amplificadores / IR")
        self.tabs.setCurrentIndex(1)
        lay.addWidget(self.tabs, 1)

        self.progress = QProgressBar(); self.progress.setRange(0, 100); self.progress.setTextVisible(False); self.progress.hide()
        self.runner.progress.connect(self.progress.setValue)
        lay.addWidget(self.progress)

        foot = QLabel("A/B/C = presets de música  •  IR 1–8 = gabinetes  •  Gravação sempre depende de confirmação.")
        foot.setObjectName("muted"); lay.addWidget(foot)

        act = QAction("Sair", self); act.triggered.connect(self.close)
        self.pedal_tab.set_enabled_pedal(False)
        self.refresh_ports()

    # ---- helpers ---------------------------------------------------------------------
    def status(self, msg: str) -> None:
        self.statusBar().showMessage(msg)

    def busy(self, msg: str) -> None:
        self.status(msg)
        self.progress.setValue(0)
        self.progress.show()
        self.tabs.setEnabled(False)
        self.btn_refresh.setEnabled(False)
        self.btn_connect.setEnabled(False)
        self.btn_sim.setEnabled(False)
        self.cb_in.setEnabled(False)
        self.cb_out.setEnabled(False)

    def idle(self) -> None:
        self.progress.hide()
        self.tabs.setEnabled(True)
        self.btn_refresh.setEnabled(True)
        self.btn_connect.setEnabled(True)
        self.btn_sim.setEnabled(True)
        self.cb_in.setEnabled(True)
        self.cb_out.setEnabled(True)

    def require_pedal(self) -> bool:
        if self.pedal and self.pedal.connected:
            return True
        QMessageBox.information(self, "Pedal", "Conecte o pedal primeiro (ou use o Modo simulado).")
        return False

    def backup(self, slot: str, params: dict) -> None:
        d = Path.home() / "Documents" / "Snow Rock 'n' Roll" / "Backups"; d.mkdir(parents=True, exist_ok=True)
        PF.save_file(d / f"slot-{slot}-{datetime.now():%Y%m%d-%H%M%S}.json", f"Backup slot {slot}", params)

    def set_connected(self, pedal: BasePedal | None) -> None:
        self.pedal = pedal
        on = bool(pedal and pedal.connected)
        self.btn_connect.setText("Desconectar" if on else "Conectar Cube Baby")
        self.lbl_state.setText(f"● {pedal.device_name or 'conectado'}" if on else "● desconectado")
        self.lbl_state.setStyleSheet(f"color:{'#38c488' if on else '#8b93a1'}")
        self.pedal_tab.set_enabled_pedal(on)

    # ---- conexão ---------------------------------------------------------------------
    def refresh_ports(self) -> None:
        self.cb_in.clear(); self.cb_out.clear()
        try:
            ins, outs = list_ports()
        except PedalError as exc:
            self.status(str(exc)); return
        self.cb_in.addItems(ins); self.cb_out.addItems(outs)
        if ins:
            self.cb_in.setCurrentIndex(guess_port(ins))
        if outs:
            self.cb_out.setCurrentIndex(guess_port(outs))
        self.status(f"{len(ins)} entrada(s) e {len(outs)} saída(s) MIDI encontradas.")

    def toggle_connection(self) -> None:
        if self.pedal and self.pedal.connected:
            self.pedal.disconnect(); self.set_connected(None); self.status("Desconectado."); return
        if self.cb_in.currentIndex() < 0 or self.cb_out.currentIndex() < 0:
            QMessageBox.information(self, "Conectar", "Nenhuma porta MIDI encontrada. Plugue o pedal e clique em Atualizar portas.")
            return
        client = CubeBabyClient()
        i, o = self.cb_in.currentIndex(), self.cb_out.currentIndex()
        self.busy("Conectando...")
        def done(_r, err):
            self.idle()
            if err:
                self.status(str(err)); QMessageBox.warning(self, "Conectar", str(err)); return
            self.set_connected(client); self.status(f"Conectado: {client.device_name}")
            self.pedal_tab.read_from_pedal()
        self.runner.submit(lambda: client.connect(i, o), done)

    def start_simulated(self) -> None:
        self.set_connected(SimulatedPedal()); self.status("Modo simulado: nada é enviado a um pedal de verdade.")
        self.pedal_tab.read_from_pedal()

    def closeEvent(self, e) -> None:  # noqa: N802
        if self.progress.isVisible():
            QMessageBox.information(self, "Operação em andamento",
                                    "Aguarde a conclusão da comunicação MIDI antes de fechar o Snow Rock ’n’ Roll.")
            e.ignore()
            return
        if self.pedal:
            self.pedal.disconnect()
        self.runner._pool.shutdown(wait=False, cancel_futures=True)
        super().closeEvent(e)


def _install_crash_handler() -> Path:
    """Registra erros do Snow Rock ’n’ Roll na pasta Documentos do aplicativo."""
    import faulthandler
    import traceback

    log_dir = Path.home() / "Documents" / "Snow Rock 'n' Roll" / "Logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "crash.log"
    fh = open(log_path, "a", buffering=1, encoding="utf-8")
    faulthandler.enable(file=fh)  # pega até crash nativo (segfault) e escreve a pilha

    def hook(exc_type, exc, tb) -> None:
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        fh.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] v{__version__}\n{text}")
        try:
            QMessageBox.critical(None, "Falha no Snow Rock ’n’ Roll", f"{text}\nSalvo em:\n{log_path}")
        except Exception:  # noqa: BLE001
            pass

    sys.excepthook = hook
    return log_path


def run(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv
    app = QApplication(argv)
    app.setApplicationName("Snow Rock ’n’ Roll")
    app.setApplicationDisplayName("Snow Rock ’n’ Roll")
    app.setWindowIcon(QIcon(str(app_icon_path())))
    _install_crash_handler()
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    win = MainWindow()
    win.show()
    if "--sim" in argv:
        win.start_simulated()
    return app.exec()