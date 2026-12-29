"""Gemeinsame Typen der Eingabemodule."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject
from PySide6.QtGui import QWindow


@dataclass(frozen=True)
class DeviceInfo:
    vendor: int
    product: int
    name: str = ""

    @property
    def id(self) -> str:
        return f"{self.vendor:04X}:{self.product:04X}"

    def __str__(self) -> str:
        return f"{self.name} ({self.id})" if self.name else self.id


@dataclass(frozen=True)
class KeyEvent:
    source: str  # "system" oder "device"
    raw: str  # Rohwert, so wie er ankommt
    code: str | None = None  # Tastenname, None = unbekanntes Signal
    pressed: bool | None = True  # None = Impuls ohne Loslassen (z. B. Drehrad)
    details: str = ""
    device: DeviceInfo | None = None
    repeat: bool = False

    @property
    def signature(self) -> str:
        """Schlüssel zum Wiedererkennen unbekannter Signale."""
        return f"{self.device.id if self.device else '-'}|{self.raw}"


class DeviceError(Exception):
    """Geräte-RAW nicht verfügbar. reason: "permission", "none" oder "failed"."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(detail or reason)
        self.reason = reason


class KeySwallower(QObject):
    """Hält Tasten von der Oberfläche fern, damit Tab, Leertaste usw. nichts auslösen."""

    def __init__(self, is_active, on_key=None):
        super().__init__()
        self._is_active = is_active
        self._on_key = on_key

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind == QEvent.Type.ShortcutOverride and self._is_active():
            event.accept()
            return True
        if kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease) and self._is_active():
            # Qt liefert dasselbe Ereignis erst ans Fenster, dann ans Widget.
            if self._on_key and isinstance(obj, QWindow):
                self._on_key(event, kind == QEvent.Type.KeyPress)
            return True
        return False
