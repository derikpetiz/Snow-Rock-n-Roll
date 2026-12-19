from pathlib import Path
import struct
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QGuiApplication
from PySide6.QtGui import (
    QPixmap, QPainter, QPainterPath, QLinearGradient, QRadialGradient,
    QColor, QPen, QBrush, QFont,
)

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)
SIZE = 256
app = QGuiApplication([])
pix = QPixmap(SIZE, SIZE)
pix.fill(Qt.transparent)
p = QPainter(pix)
p.setRenderHint(QPainter.Antialiasing, True)
p.setRenderHint(QPainter.SmoothPixmapTransform, True)

# Moldura premium grafite e vinho.
outer = QPainterPath()
outer.addRoundedRect(QRectF(3, 3, 250, 250), 48, 48)
bg = QLinearGradient(0, 0, 256, 256)
bg.setColorAt(0, QColor("#090b10"))
bg.setColorAt(.55, QColor("#28101a"))
bg.setColorAt(1, QColor("#080a0f"))
p.fillPath(outer, QBrush(bg))
p.setPen(QPen(QColor("#d7dbe2"), 2.5))
p.drawPath(outer)
inner = QPainterPath()
inner.addRoundedRect(QRectF(9, 9, 238, 238), 42, 42)
p.setPen(QPen(QColor("#8f1935"), 2))
p.drawPath(inner)

# Halo rubi.
halo = QRadialGradient(128, 120, 135)
halo.setColorAt(0, QColor(174, 27, 58, 145))
halo.setColorAt(1, QColor(174, 27, 58, 0))
p.fillRect(QRectF(12, 12, 232, 232), QBrush(halo))

# Gabinete de amplificador.
cab = QPainterPath()
cab.addRoundedRect(QRectF(36, 126, 184, 99), 13, 13)
cabg = QLinearGradient(0, 126, 0, 225)
cabg.setColorAt(0, QColor("#363a42"))
cabg.setColorAt(1, QColor("#080a0e"))
p.fillPath(cab, QBrush(cabg))
p.setPen(QPen(QColor("#b0a39b"), 2))
p.drawPath(cab)
mesh = QRectF(47, 139, 162, 72)
p.fillRect(mesh, QColor("#11151b"))
p.setPen(QPen(QColor("#95613f"), 1.4))
p.drawRoundedRect(mesh, 6, 6)
p.setPen(QPen(QColor("#777f8a"), 2))
p.drawEllipse(QRectF(94, 146, 68, 68))
p.setPen(QPen(QColor("#343b46"), 5))
p.drawEllipse(QRectF(101, 153, 54, 54))
p.setPen(QPen(QColor("#8e263f"), 4))
p.drawEllipse(QRectF(112, 164, 32, 32))
p.setPen(Qt.NoPen)
p.setBrush(QColor("#d3d6dc"))
for x in (64, 84, 104, 152, 172, 192):
    p.drawEllipse(QRectF(x-3, 145, 6, 6))

# Corpo de guitarra single-cut estilo Les Paul, sem marca/logotipo.
body = QPainterPath()
body.moveTo(119, 29)
body.lineTo(137, 29)
body.lineTo(145, 42)
body.lineTo(143, 56)
body.lineTo(137, 63)
body.lineTo(137, 99)
body.cubicTo(154, 107, 164, 120, 162, 137)
body.cubicTo(160, 150, 151, 156, 149, 168)
body.cubicTo(147, 183, 157, 193, 153, 208)
body.cubicTo(149, 224, 137, 237, 128, 242)
body.cubicTo(119, 237, 107, 224, 103, 208)
body.cubicTo(99, 193, 109, 183, 107, 168)
body.cubicTo(105, 156, 96, 150, 94, 137)
body.cubicTo(92, 120, 102, 107, 119, 99)
body.lineTo(119, 63)
body.lineTo(113, 56)
body.lineTo(111, 42)
body.closeSubpath()
g = QLinearGradient(92, 50, 165, 235)
g.setColorAt(0, QColor("#f16b78"))
g.setColorAt(.28, QColor("#a91d3d"))
g.setColorAt(.58, QColor("#3e0c19"))
g.setColorAt(.82, QColor("#d12e50"))
g.setColorAt(1, QColor("#250811"))
p.fillPath(body, QBrush(g))
p.setPen(QPen(QColor("#e4d9cf"), 2.5))
p.drawPath(body)

# Braço, escala e headstock.
p.setPen(QPen(QColor("#c8cbd1"), 1.7))
p.setBrush(QColor("#151a22"))
p.drawRoundedRect(QRectF(119, 60, 18, 112), 3, 3)
p.setBrush(QColor("#11151b"))
p.drawRoundedRect(QRectF(113, 34, 30, 22), 5, 5)
p.setPen(QPen(QColor("#aab0ba"), 1))
for y in (72, 84, 96, 108, 120, 132, 144, 156):
    p.drawLine(119, y, 137, y)
# Cordas.
p.setPen(QPen(QColor("#e8e8e6"), .8))
for x in (122, 125, 128, 131, 134):
    p.drawLine(x, 39, x, 204)
# Captadores e ponte.
p.setPen(QPen(QColor("#343b45"), 1.5))
p.setBrush(QColor("#c3c7cf"))
p.drawRoundedRect(QRectF(113, 165, 30, 7), 2, 2)
p.drawRoundedRect(QRectF(113, 184, 30, 7), 2, 2)
p.setBrush(QColor("#9da4ae"))
p.drawRoundedRect(QRectF(116, 197, 24, 5), 2, 2)
# Knobs.
p.setBrush(QColor("#0b0e13"))
p.setPen(QPen(QColor("#d0c5bc"), 1))
for x, y in ((105, 192), (151, 192), (108, 211), (148, 211)):
    p.drawEllipse(QRectF(x-4, y-4, 8, 8))
# Brilhos e raio.
p.setPen(QPen(QColor("#ff526c"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
bolt = QPainterPath()
bolt.moveTo(25, 61); bolt.lineTo(39, 49); bolt.lineTo(34, 69); bolt.lineTo(47, 62)
p.drawPath(bolt)
bolt2 = QPainterPath()
bolt2.moveTo(231, 61); bolt2.lineTo(217, 49); bolt2.lineTo(222, 69); bolt2.lineTo(209, 62)
p.drawPath(bolt2)

p.end()
png_path = ASSETS / "snow_rock_icon.png"
if not pix.save(str(png_path), "PNG"):
    raise RuntimeError("Não foi possível salvar o PNG do ícone")
png = png_path.read_bytes()
header = struct.pack("<HHH", 0, 1, 1)
entry = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 22)
ico_path = ASSETS / "snow_rock_icon.ico"
ico_path.write_bytes(header + entry + png)
print(f"ICON_PNG={png_path} ({png_path.stat().st_size} bytes)")
print(f"ICON_ICO={ico_path} ({ico_path.stat().st_size} bytes)")