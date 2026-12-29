"""Windows: Fensternachrichten (WM_KEYDOWN) und Raw Input (WM_INPUT).

Es wird bewusst kein globaler Tastatur-Hook verwendet. Beide Wege liefern nur
Eingaben, solange das Fenster im Vordergrund ist.
"""

from __future__ import annotations

import ctypes
import re
from ctypes import wintypes as w

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtWidgets import QApplication

from .. import keycodes
from ..layouts import KNOWN_DEVICES
from .base import DeviceError, DeviceInfo, KeyEvent, KeySwallower

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
hid = ctypes.WinDLL("hid")

WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
WM_INPUT = 0x00FF
VK_CONTROL, VK_MENU, VK_SNAPSHOT, VK_F4 = 0x11, 0x12, 0x2C, 0x73
RIM_TYPEMOUSE, RIM_TYPEKEYBOARD, RIM_TYPEHID = 0, 1, 2
RID_INPUT = 0x10000003
RIDI_PREPARSEDDATA, RIDI_DEVICENAME, RIDI_DEVICEINFO = 0x20000005, 0x20000007, 0x2000000B
RIDEV_REMOVE, RIDEV_NOHOTKEYS = 0x1, 0x200
HIDP_STATUS_SUCCESS = 0x00110000
ERROR = 0xFFFFFFFF


class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [("page", w.USHORT), ("usage", w.USHORT), ("flags", w.DWORD), ("hwnd", w.HWND)]


class RAWINPUTDEVICELIST(ctypes.Structure):
    _fields_ = [("handle", w.HANDLE), ("type", w.DWORD)]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        ("type", w.DWORD), ("size", w.DWORD), ("device", w.HANDLE), ("wParam", w.WPARAM),
    ]


class RAWKEYBOARD(ctypes.Structure):
    _fields_ = [
        ("make", w.USHORT), ("flags", w.USHORT), ("reserved", w.USHORT), ("vk", w.USHORT),
        ("message", w.UINT), ("extra", w.ULONG),
    ]


class RAWMOUSE(ctypes.Structure):
    _fields_ = [
        ("flags", w.USHORT), ("_pad", w.USHORT), ("button_flags", w.USHORT),
        ("button_data", w.USHORT), ("raw_buttons", w.ULONG), ("x", w.LONG), ("y", w.LONG),
        ("extra", w.ULONG),
    ]


class HID_INFO(ctypes.Structure):
    _fields_ = [
        ("vendor", w.DWORD), ("product", w.DWORD), ("version", w.DWORD),
        ("page", w.USHORT), ("usage", w.USHORT),
    ]


class RID_DEVICE_INFO(ctypes.Structure):
    # Die Union ist 24 Byte groß, gebraucht wird nur der HID-Teil.
    class _U(ctypes.Union):
        _fields_ = [("hid", HID_INFO), ("_size", ctypes.c_byte * 24)]

    _fields_ = [("size", w.DWORD), ("type", w.DWORD), ("u", _U)]


class USAGE_AND_PAGE(ctypes.Structure):
    _fields_ = [("usage", w.USHORT), ("page", w.USHORT)]


user32.GetRawInputData.argtypes = [w.HANDLE, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT), w.UINT]
user32.GetRawInputData.restype = w.UINT
user32.GetRawInputDeviceInfoW.argtypes = [w.HANDLE, w.UINT, w.LPVOID, ctypes.POINTER(w.UINT)]
user32.GetRawInputDeviceInfoW.restype = w.UINT
user32.GetRawInputDeviceList.argtypes = [w.LPVOID, ctypes.POINTER(w.UINT), w.UINT]
user32.GetRawInputDeviceList.restype = w.UINT
user32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(RAWINPUTDEVICE), w.UINT, w.UINT]
user32.RegisterRawInputDevices.restype = w.BOOL
user32.PeekMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT]
kernel32.CreateFileW.argtypes = [
    w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE,
]
kernel32.CreateFileW.restype = w.HANDLE
kernel32.CloseHandle.argtypes = [w.HANDLE]
hid.HidD_GetProductString.argtypes = [w.HANDLE, w.LPVOID, w.ULONG]
hid.HidD_GetProductString.restype = w.BOOLEAN
hid.HidP_GetUsagesEx.argtypes = [
    ctypes.c_int, w.USHORT, ctypes.POINTER(USAGE_AND_PAGE), ctypes.POINTER(w.ULONG),
    w.LPVOID, ctypes.c_char_p, w.ULONG,
]
hid.HidP_GetUsagesEx.restype = ctypes.c_ulong


def scancode_text(make: int, e0: bool, e1: bool = False) -> str:
    prefix = "E1 " if e1 else "E0 " if e0 else ""
    return f"{prefix}{make:02X}"


def _is_altgr_ghost(msg: w.MSG) -> bool:
    """AltGr erzeugt bei vielen Layouts ein künstliches linkes Strg.

    Es liegt mit gleichem Zeitstempel direkt vor dem rechten Alt in der Warteschlange.
    """
    if msg.wParam != VK_CONTROL or msg.lParam >> 24 & 1:
        return False
    following = w.MSG()
    if not user32.PeekMessageW(ctypes.byref(following), None, 0, 0, 0):
        return False
    return (
        following.message in (WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP)
        and following.wParam == VK_MENU
        and bool(following.lParam >> 24 & 1)
        and following.time == msg.time
    )


class SystemCapture(QAbstractNativeEventFilter):
    def __init__(self, emit, is_active):
        super().__init__()
        self._emit = emit
        self._is_active = is_active
        self._down: set[tuple[int, bool, int]] = set()
        self._swallower = KeySwallower(is_active)

    def start(self) -> None:
        app = QApplication.instance()
        app.installNativeEventFilter(self)
        app.installEventFilter(self._swallower)

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) != b"windows_generic_MSG":
            return False, 0
        msg = w.MSG.from_address(int(message))
        if msg.message not in (WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP):
            return False, 0
        if not self._is_active():
            return False, 0
        if not _is_altgr_ghost(msg):
            self._handle(msg)
        # Alt+F4 soll das Fenster weiterhin schließen.
        return not (msg.message == WM_SYSKEYDOWN and msg.wParam == VK_F4), 0

    def _handle(self, msg) -> None:
        scancode = msg.lParam >> 16 & 0xFF
        extended = bool(msg.lParam >> 24 & 1)
        vk = msg.wParam & 0xFF
        pressed = msg.message in (WM_KEYDOWN, WM_SYSKEYDOWN)
        key = (scancode, extended, vk if scancode == 0 else 0)
        # Die Druck-Taste meldet nur das Loslassen: als Impuls werten.
        pulse = not pressed and vk == VK_SNAPSHOT and key not in self._down
        if pressed:
            self._down.add(key)
        else:
            self._down.discard(key)
        self._emit(KeyEvent(
            source="system",
            raw=scancode_text(scancode, extended),
            code=keycodes.from_win_message(scancode, extended, vk),
            pressed=None if pulse else pressed,
            details=f"VK {vk:02X}",
            repeat=pressed and bool(msg.lParam >> 30 & 1),
        ))


class DeviceCapture(QAbstractNativeEventFilter):
    def __init__(self, emit, is_active):
        super().__init__()
        self._emit = emit
        self._is_active = is_active
        self._registered: list[tuple[int, int]] = []
        self._devices: dict[int, DeviceInfo | None] = {}
        self._keyboards: set[str] = set()
        self._preparsed: dict[int, ctypes.Array | None] = {}
        self._down: dict[tuple[int, int], set[tuple[int, int]]] = {}
        self._last: dict[tuple[int, int], bytes] = {}
        self._held_keys: set[tuple[int, int, int]] = set()

    # --- Start und Stopp ---

    def start(self) -> None:
        self._registered = self._collections()
        if not self._register(self._registered, 0, RIDEV_NOHOTKEYS) and not self._register(
            self._registered, 0, 0
        ):
            raise DeviceError("failed", str(ctypes.WinError(ctypes.get_last_error())))
        QApplication.instance().installNativeEventFilter(self)

    def stop(self) -> None:
        QApplication.instance().removeNativeEventFilter(self)
        self._register(self._registered, RIDEV_REMOVE, RIDEV_REMOVE)

    def devices(self) -> list[DeviceInfo]:
        """Alle Geräte mit Tastaturfunktion."""
        found = {}
        for handle, kind in self._device_list():
            info = self._device(handle)
            if kind == RIM_TYPEKEYBOARD and info:
                found.setdefault(info.id, info)
        self._keyboards = set(found)
        return list(found.values())

    @staticmethod
    def _register(usages, flags: int, keyboard_flags: int) -> bool:
        items = (RAWINPUTDEVICE * len(usages))(*[
            (page, usage, keyboard_flags if (page, usage) == (1, 6) else flags, None)
            for page, usage in usages
        ])
        return bool(user32.RegisterRawInputDevices(
            items, len(items), ctypes.sizeof(RAWINPUTDEVICE)))

    @staticmethod
    def _device_list() -> list[tuple[int, int]]:
        size = ctypes.sizeof(RAWINPUTDEVICELIST)
        count = w.UINT()
        user32.GetRawInputDeviceList(None, ctypes.byref(count), size)
        items = (RAWINPUTDEVICELIST * max(count.value, 1))()
        got = user32.GetRawInputDeviceList(items, ctypes.byref(count), size)
        return [] if got == ERROR else [(i.handle or 0, i.type) for i in items[:got]]

    def _collections(self) -> list[tuple[int, int]]:
        """Alle HID-Sammlungen, die zu einer Tastatur gehören können."""
        keyboards = {d.id for d in self.devices()}
        usages = [(1, 6), (0x0C, 1), (1, 0x80)]
        for handle, kind in self._device_list():
            info = self._device(handle)
            if kind != RIM_TYPEHID or not info or info.id not in keyboards:
                continue
            data = RID_DEVICE_INFO()
            size = w.UINT(ctypes.sizeof(data))
            data.size = size.value
            result = user32.GetRawInputDeviceInfoW(
                handle, RIDI_DEVICEINFO, ctypes.byref(data), ctypes.byref(size))
            usage = (data.u.hid.page, data.u.hid.usage)
            # Seite 0x0D sind Touchpads und Stifte.
            if result != ERROR and usage[0] not in (0, 0x0D) and usage not in usages:
                usages.append(usage)
        # Bekannte Tastaturen melden Sondertasten zum Teil über ein Mausinterface.
        if any((d.vendor, d.product) in KNOWN_DEVICES for d in self._devices.values() if d):
            usages.append((1, 2))
        return usages

    def _device(self, handle: int) -> DeviceInfo | None:
        if handle not in self._devices:
            self._devices[handle] = self._query_device(handle) if handle else None
        return self._devices[handle]

    @staticmethod
    def _query_device(handle: int) -> DeviceInfo | None:
        size = w.UINT()
        user32.GetRawInputDeviceInfoW(handle, RIDI_DEVICENAME, None, ctypes.byref(size))
        path = ctypes.create_unicode_buffer(size.value + 1)
        if user32.GetRawInputDeviceInfoW(
            handle, RIDI_DEVICENAME, path, ctypes.byref(size)) == ERROR:
            return None
        # USB: VID_1044&PID_7A03, Bluetooth: VID&0002054C_PID&05C4
        match = re.search(r"VID[_&](?:[0-9A-F]{4})?([0-9A-F]{4})[_&]PID[_&]([0-9A-F]{4})",
                          path.value, re.I)
        if not match:
            return DeviceInfo(0, 0, "PS/2 / intern")
        name = ""
        # Zugriff 0: nur Eigenschaften lesen, das Gerät bleibt für Windows frei.
        file = kernel32.CreateFileW(path.value, 0, 3, None, 3, 0, None)
        if file and file != w.HANDLE(-1).value:
            text = ctypes.create_unicode_buffer(127)
            if hid.HidD_GetProductString(file, text, ctypes.sizeof(text)):
                name = text.value.strip()
            kernel32.CloseHandle(file)
        return DeviceInfo(int(match[1], 16), int(match[2], 16), name)

    # --- Ereignisse ---

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) != b"windows_generic_MSG":
            return False, 0
        msg = w.MSG.from_address(int(message))
        if msg.message == WM_INPUT and self._is_active():
            data = self._read(msg.lParam)
            if data:
                self._dispatch(data)
        return False, 0  # Windows räumt die Daten im Standardhandler auf

    @staticmethod
    def _read(handle: int) -> bytes | None:
        header = ctypes.sizeof(RAWINPUTHEADER)
        size = w.UINT()
        user32.GetRawInputData(handle, RID_INPUT, None, ctypes.byref(size), header)
        if not size.value:
            return None
        buffer = ctypes.create_string_buffer(size.value)
        got = user32.GetRawInputData(handle, RID_INPUT, buffer, ctypes.byref(size), header)
        return None if got == ERROR else buffer.raw[:got]

    def _dispatch(self, data: bytes) -> None:
        header = RAWINPUTHEADER.from_buffer_copy(data)
        body = data[ctypes.sizeof(RAWINPUTHEADER):]
        handle = header.device or 0
        if header.type == RIM_TYPEKEYBOARD:
            self._keyboard(handle, RAWKEYBOARD.from_buffer_copy(body))
        elif header.type == RIM_TYPEHID:
            size, count = (int.from_bytes(body[i:i + 4], "little") for i in (0, 4))
            for n in range(count):
                self._report(handle, body[8 + n * size: 8 + (n + 1) * size])
        elif header.type == RIM_TYPEMOUSE:
            self._mouse(handle, RAWMOUSE.from_buffer_copy(body))

    def _keyboard(self, handle: int, key: RAWKEYBOARD) -> None:
        e0, e1 = bool(key.flags & 2), bool(key.flags & 4)
        code, ignore = keycodes.from_win_rawinput(key.make, e0, e1, key.vk)
        if ignore:
            return
        pressed = not key.flags & 1
        ident = (handle, key.make, key.flags & 6)
        repeat = pressed and ident in self._held_keys
        # Meldet Windows bei Druck nur das Loslassen, zählt das als Impuls.
        pulse = not pressed and key.vk == VK_SNAPSHOT and ident not in self._held_keys
        (self._held_keys.add if pressed else self._held_keys.discard)(ident)
        self._emit(KeyEvent(
            source="device",
            raw=scancode_text(key.make, e0, e1),
            code=code,
            pressed=None if pulse else pressed,
            details=f"Make {key.make:04X} Flags {key.flags:04X} VK {key.vk:02X}",
            device=self._device(handle),
            repeat=repeat,
        ))

    def _report(self, handle: int, report: bytes) -> None:
        """HID-Report: Medientasten, Drehräder und Hersteller-Sondertasten."""
        info = self._device(handle)
        if info is None or info.id not in self._keyboards or not report:
            return
        ident = (handle, report[0])
        usages = self._usages(handle, report)
        text = "HID " + report.hex(" ").upper()
        before = self._down.get(ident, set())
        self._down[ident] = usages
        for page, usage in sorted(before - usages):
            self._emit(self._usage_event(page, usage, False, text, info))
        for page, usage in sorted(usages - before):
            self._emit(self._usage_event(page, usage, True, text, info))
        if usages or before:
            return
        # Kein Tastenfeld im Report: Rohdaten zeigen, wenn sich etwas geändert hat.
        if any(report[1:]) and self._last.get(ident) != report:
            self._emit(KeyEvent("device", text, pressed=None, device=info))
        self._last[ident] = report

    @staticmethod
    def _usage_event(page, usage, pressed, text, info) -> KeyEvent:
        return KeyEvent(
            source="device",
            raw=f"Usage {page:02X}:{usage:02X}",
            code=keycodes.from_hid(page, usage),
            pressed=pressed,
            details=text,
            device=info,
        )

    def _usages(self, handle: int, report: bytes) -> set[tuple[int, int]]:
        if handle not in self._preparsed:
            size = w.UINT()
            user32.GetRawInputDeviceInfoW(handle, RIDI_PREPARSEDDATA, None, ctypes.byref(size))
            data = ctypes.create_string_buffer(size.value) if size.value else None
            if data is not None and user32.GetRawInputDeviceInfoW(
                handle, RIDI_PREPARSEDDATA, data, ctypes.byref(size)) == ERROR:
                data = None
            self._preparsed[handle] = data
        data = self._preparsed[handle]
        if data is None:
            return set()
        count = w.ULONG(64)
        items = (USAGE_AND_PAGE * 64)()
        status = hid.HidP_GetUsagesEx(
            0, 0, items, ctypes.byref(count), data, report, len(report))
        if status != HIDP_STATUS_SUCCESS:
            return set()
        return {(i.page, i.usage) for i in items[:count.value] if i.usage}

    def _mouse(self, handle: int, mouse: RAWMOUSE) -> None:
        info = self._device(handle)
        if info is None or (info.vendor, info.product) not in KNOWN_DEVICES:
            return
        self._emit(KeyEvent(
            source="device",
            raw=f"Maus {mouse.button_flags:04X} {mouse.button_data:04X} {mouse.x} {mouse.y}",
            pressed=None,
            details=f"Flags {mouse.flags:04X}",
            device=info,
        ))
