"""Linux: Qt-Tastenereignisse (X11 und Wayland) und evdev (/dev/input)."""

from __future__ import annotations

import errno
import fcntl
import glob
import os
import struct

from PySide6.QtCore import QSocketNotifier
from PySide6.QtWidgets import QApplication

from .. import keycodes
from ..layouts import KNOWN_DEVICES
from .base import DeviceError, DeviceInfo, KeyEvent, KeySwallower

EV_KEY, EV_REL, EV_ABS, EV_MSC = 1, 2, 3, 4
MSC_SCAN = 4
KEY_A, KEY_VOLUMEUP = 30, 115
EVENT = struct.Struct("@llHHi")


class SystemCapture:
    def __init__(self, emit, is_active):
        self._emit = emit
        self._filter = KeySwallower(is_active, self._handle)

    def start(self) -> None:
        QApplication.instance().installEventFilter(self._filter)

    def _handle(self, event, pressed: bool) -> None:
        # Bei Tastenwiederholung meldet X11 auch das Loslassen mehrfach.
        if event.isAutoRepeat() and not pressed:
            return
        scancode = event.nativeScanCode()
        self._emit(KeyEvent(
            source="system",
            raw=f"{scancode:02X}",
            code=keycodes.EVDEV.get(scancode - 8),  # X11 und Wayland zählen ab 8
            pressed=pressed,
            details=f"Keycode {scancode} Keysym {event.nativeVirtualKey():X}",
            repeat=event.isAutoRepeat(),
        ))


def _ior(number: int, size: int) -> int:
    return 2 << 30 | size << 16 | ord("E") << 8 | number


def _ioctl(fd: int, number: int, size: int) -> bytes:
    buffer = bytearray(size)
    try:
        fcntl.ioctl(fd, _ior(number, size), buffer)
    except OSError:
        pass
    return bytes(buffer)


def _has_bit(data: bytes, bit: int) -> bool:
    return bool(data[bit // 8] >> bit % 8 & 1)


class DeviceCapture:
    def __init__(self, emit, is_active):
        self._emit = emit
        self._is_active = is_active
        self._open: dict[int, tuple[DeviceInfo, QSocketNotifier]] = {}
        self._scan: dict[int, int] = {}
        self._keyboards: dict[str, DeviceInfo] = {}

    def start(self) -> None:
        found, denied = [], False
        for path in sorted(glob.glob("/dev/input/event*")):
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError as error:
                denied |= error.errno in (errno.EACCES, errno.EPERM)
                continue
            _, vendor, product, _ = struct.unpack("4H", _ioctl(fd, 0x02, 8))
            name = _ioctl(fd, 0x06, 256).split(b"\0")[0].decode(errors="replace")
            keys = _ioctl(fd, 0x20 + EV_KEY, 96)
            info = DeviceInfo(vendor, product, name)
            if _has_bit(keys, KEY_A):
                self._keyboards.setdefault(info.id, info)
            found.append((fd, info))
        for fd, info in found:
            # Auch Medien- und Mausinterfaces derselben Tastatur mitlesen
            if info.id in self._keyboards:
                notifier = QSocketNotifier(fd, QSocketNotifier.Type.Read)
                notifier.activated.connect(lambda *_, fd=fd: self._read(fd))
                self._open[fd] = (info, notifier)
            else:
                os.close(fd)
        if not self._open:
            raise DeviceError("permission" if denied else "none")

    def stop(self) -> None:
        for fd in list(self._open):
            self._close(fd)

    def devices(self) -> list[DeviceInfo]:
        return list(self._keyboards.values())

    def _close(self, fd: int) -> None:
        _, notifier = self._open.pop(fd)
        notifier.setEnabled(False)
        os.close(fd)

    def _read(self, fd: int) -> None:
        if fd not in self._open:
            return
        try:
            data = os.read(fd, EVENT.size * 64)
        except BlockingIOError:
            return
        except OSError:  # Tastatur abgezogen
            self._close(fd)
            return
        if self._is_active():
            info = self._open[fd][0]
            for _, _, kind, number, value in EVENT.iter_unpack(data):
                self.decode(fd, info, kind, number, value)

    def decode(self, fd: int, info: DeviceInfo, kind: int, number: int, value: int) -> None:
        known = (info.vendor, info.product) in KNOWN_DEVICES
        if kind == EV_MSC and number == MSC_SCAN:
            self._scan[fd] = value & 0xFFFFFFFF
        elif kind == EV_KEY:
            if 0x110 <= number <= 0x117 and not known:  # Maustasten
                return
            scan = self._scan.pop(fd, None)
            self._emit(KeyEvent(
                source="device",
                raw=f"KEY {number}",
                code=keycodes.EVDEV.get(number),
                pressed=value != 0,
                details="" if scan is None else f"MSC_SCAN {scan:X}",
                device=info,
                repeat=value == 2,
            ))
        elif known and value and kind in (EV_REL, EV_ABS):
            name = "REL" if kind == EV_REL else "ABS"
            self._emit(KeyEvent("device", f"{name} {number} = {value}", pressed=None, device=info))
