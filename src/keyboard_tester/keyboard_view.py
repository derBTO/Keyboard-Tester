"""Gezeichnete Tastatur, passt sich der Fenstergröße an."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QToolTip, QWidget

from . import layouts
from .i18n import tr
from .state import TestState

BOARD, KEY, KEY_EDGE = QColor("#15181d"), QColor("#2b3038"), QColor("#3d444f")
TEXT, MUTED = QColor("#e8eaed"), QColor("#9aa3af")
DONE, DONE_EDGE, HELD = QColor("#1f8a3b"), QColor("#35b558"), QColor("#4ade6a")
TEACH = QColor("#f5b942")
EXTRAS_PER_ROW = 9


class KeyboardView(QWidget):
    clicked = Signal()
    menu_requested = Signal(str, object)

    def __init__(self, state: TestState, legend: layouts.Legend):
        super().__init__()
        self.state = state
        self.legend = legend
        self.teaching: str | None = None
        self.names: dict[str, str] = {}  # Namen unbekannter Signale
        self.setMouseTracking(True)
        self.setMinimumSize(760, 270)

    # --- Geometrie ---

    def _all_keys(self) -> list[layouts.Key]:
        width, height = self.state.keyboard.size
        keys = list(self.state.keyboard.keys)
        w = width / EXTRAS_PER_ROW
        for n, code in enumerate(self.state.extras):
            keys.append(layouts.Key(
                code, n % EXTRAS_PER_ROW * w, height + 0.75 + n // EXTRAS_PER_ROW, w))
        return keys

    def _transform(self, keys) -> tuple[float, float, float]:
        width = max(k.x + k.w for k in keys)
        height = max(k.y + k.h for k in keys)
        scale = min((self.width() - 28) / width, (self.height() - 28) / height)
        return scale, (self.width() - width * scale) / 2, (self.height() - height * scale) / 2

    @staticmethod
    def _path(key: layouts.Key, scale: float, dx: float, dy: float) -> QPainterPath:
        gap, radius = scale * 0.05, scale * 0.12
        x, y = dx + key.x * scale + gap, dy + key.y * scale + gap
        w, h = key.w * scale - 2 * gap, key.h * scale - 2 * gap
        path = QPainterPath()
        if key.iso_enter:  # oben 1,5 breit, unten 1,25
            upper, lower = QPainterPath(), QPainterPath()
            upper.addRoundedRect(QRectF(x, y, w, scale - 2 * gap), radius, radius)
            lower.addRoundedRect(QRectF(x + scale / 4, y, w - scale / 4, h), radius, radius)
            return upper.united(lower)
        path.addRoundedRect(QRectF(x, y, w, h), radius, radius)
        return path

    def key_at(self, point: QPointF) -> layouts.Key | None:
        keys = self._all_keys()
        scale, dx, dy = self._transform(keys)
        return next((k for k in keys if self._path(k, scale, dx, dy).contains(point)), None)

    # --- Zeichnen ---

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(BOARD)
        painter.drawRoundedRect(self.rect(), 12, 12)
        keys = self._all_keys()
        scale, dx, dy = self._transform(keys)
        for key in keys:
            self._paint_key(painter, key, self._path(key, scale, dx, dy), scale)
        if self.state.extras:
            painter.setPen(MUTED)
            painter.setFont(self._font(scale * 0.24))
            top = dy + self.state.keyboard.size[1] * scale
            painter.drawText(QRectF(dx, top, self.width(), scale * 0.7),
                             Qt.AlignmentFlag.AlignVCenter, tr("extras"))

    @staticmethod
    def _font(pixels: float, bold: bool = False) -> QFont:
        font = QFont()
        font.setPixelSize(max(7, round(pixels)))
        font.setBold(bold)
        return font

    def _paint_key(self, painter, key, path, scale) -> None:
        count = self.state.counts.get(key.code, 0)
        held = key.code in self.state.held
        teaching = key.code == self.teaching
        fill = HELD if held else DONE if count else KEY
        edge = TEACH if teaching else TEXT if held else DONE_EDGE if count else KEY_EDGE
        pen = QPen(edge, 2.5 if held or teaching else 1)
        if key.special and not count and not teaching:
            pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(fill)
        painter.drawPath(path)

        ink = QColor("#08210f") if held else TEXT
        soft = ink if held or count else MUTED
        box = path.boundingRect().adjusted(scale * 0.1, scale * 0.06, -scale * 0.1, -scale * 0.06)
        if key.iso_enter:
            box.setLeft(box.left() + scale / 4)
        base, shifted, altgr = self._label(key.code)
        flag = Qt.AlignmentFlag
        if shifted:
            painter.setFont(self._font(scale * 0.28, True))
            painter.setPen(ink)
            painter.drawText(box, flag.AlignLeft | flag.AlignBottom, base)
            painter.setPen(soft)
            painter.drawText(box, flag.AlignLeft | flag.AlignTop, shifted)
        else:
            single = len(base) == 1
            font = self._font(scale * (0.36 if single else 0.25), single)
            wide = QFontMetricsF(font).horizontalAdvance(base)
            if wide > box.width():
                font.setPixelSize(max(6, int(font.pixelSize() * box.width() / wide)))
            painter.setFont(font)
            painter.setPen(ink)
            painter.drawText(box, flag.AlignCenter, base)
        painter.setPen(soft)
        painter.setFont(self._font(scale * 0.22))
        if altgr:
            painter.drawText(box, flag.AlignRight | flag.AlignBottom, altgr)
        if count > 1:  # Mehrfachzählung macht prellende Kontakte sichtbar
            painter.drawText(box, flag.AlignRight | flag.AlignTop, str(min(count, 999)))

    def _label(self, code: str) -> tuple[str, str, str]:
        if code in self.names:
            return self.names[code], "", ""
        return layouts.label(code, self.legend, self.state.keyboard)

    # --- Maus ---

    def mousePressEvent(self, event):
        self.clicked.emit()

    def contextMenuEvent(self, event):
        key = self.key_at(QPointF(event.pos()))
        if key:
            self.menu_requested.emit(key.code, event.globalPos())

    def mouseMoveEvent(self, event):
        key = self.key_at(event.position())
        if key is None:
            QToolTip.hideText()
            return
        name = self.names.get(key.code) or layouts.full_label(
            key.code, self.legend, self.state.keyboard)
        count = self.state.counts.get(key.code, 0)
        text = tr("tip_done", key=name, n=count) if count else tr("tip_open", key=name)
        if key.special:
            text += "\n" + tr("tip_special")
        QToolTip.showText(event.globalPosition().toPoint(), text, self)
