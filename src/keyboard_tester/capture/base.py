"""Types shared by the input modules."""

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
    source: str  # "system" or "device"
    raw: str  # raw value as it arrives
    code: str | None = None  # key name, None = unknown signal
    pressed: bool | None = True  # None = pulse without release (e.g. a wheel)
    details: str = ""
    device: DeviceInfo | None = None
    repeat: bool = False

    @property
    def signature(self) -> str:
        """Key for recognising unknown signals again."""
        return f"{self.device.id if self.device else '-'}|{self.raw}"


class DeviceError(Exception):
    """Device RAW not available. reason: "permission", "none" or "failed"."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(detail or reason)
        self.reason = reason


class KeySwallower(QObject):
    """Keeps keys away from the UI so that Tab, Space etc. trigger nothing."""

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
            # Qt delivers the same event to the window first, then to the widget.
            if self._on_key and isinstance(obj, QWindow):
                self._on_key(event, kind == QEvent.Type.KeyPress)
            return True
        return False
