"""macOS: NSEvent (ohne Freigabe) und IOKit HID (Freigabe "Eingabeüberwachung")."""

from __future__ import annotations

import ctypes
from ctypes import c_bool, c_char_p, c_int32, c_long, c_uint32, c_ulong, c_void_p

from PySide6.QtCore import QAbstractNativeEventFilter
from PySide6.QtWidgets import QApplication

from .. import keycodes
from ..layouts import KNOWN_DEVICES
from .base import DeviceError, DeviceInfo, KeyEvent, KeySwallower

_FRAMEWORKS = "/System/Library/Frameworks"
objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
cf = ctypes.CDLL(f"{_FRAMEWORKS}/CoreFoundation.framework/CoreFoundation")
iokit = ctypes.CDLL(f"{_FRAMEWORKS}/IOKit.framework/IOKit")
carbon = ctypes.CDLL(f"{_FRAMEWORKS}/Carbon.framework/Carbon")


def _bind(library, name, result, *arguments):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = arguments
    return function


_selector = _bind(objc, "sel_registerName", c_void_p, c_char_p)
_send_address = ctypes.cast(objc.objc_msgSend, c_void_p).value


def _message(name: str, result):
    """Objective-C-Methode ohne Argumente als Funktion."""
    selector = _selector(name.encode())
    function = ctypes.CFUNCTYPE(result, c_void_p, c_void_p)(_send_address)
    return lambda target: function(target, selector)


_type = _message("type", c_ulong)
_key_code = _message("keyCode", ctypes.c_ushort)
_flags = _message("modifierFlags", c_ulong)
_is_repeat = _message("isARepeat", c_bool)
_subtype = _message("subtype", ctypes.c_short)
_data1 = _message("data1", c_long)

KEY_DOWN, KEY_UP, FLAGS_CHANGED, SYSTEM_DEFINED = 10, 11, 12, 14
COMMAND = 1 << 20
KVK_CAPS_LOCK = 0x39
# Taste -> Bit in modifierFlags, getrennt nach links und rechts
MODIFIER_BITS = {
    0x3B: 0x0001, 0x38: 0x0002, 0x3C: 0x0004, 0x37: 0x0008, 0x36: 0x0010,
    0x3A: 0x0020, 0x3D: 0x0040, 0x3E: 0x2000, 0x3F: 0x800000,
}
# NX_KEYTYPE_*: Sondertasten der obersten Reihe
MEDIA_KEYS = {
    0: "AudioVolumeUp", 1: "AudioVolumeDown", 2: "BrightnessUp", 3: "BrightnessDown",
    7: "AudioVolumeMute", 14: "Eject", 16: "MediaPlayPause", 17: "MediaTrackNext",
    18: "MediaTrackPrevious", 19: "MediaTrackNext", 20: "MediaTrackPrevious",
}

ISO_TYPE = int.from_bytes(b"ISO ", "big")
try:
    _kbd_type = _bind(carbon, "LMGetKbdType", ctypes.c_uint8)
    _layout_type = _bind(carbon, "KBGetLayoutType", c_uint32, ctypes.c_int16)
except AttributeError:  # alte Carbon-Funktionen, könnten einmal wegfallen
    _kbd_type = _layout_type = None


def _is_iso() -> bool:
    return bool(_layout_type) and _layout_type(_kbd_type()) == ISO_TYPE


class SystemCapture(QAbstractNativeEventFilter):
    def __init__(self, emit, is_active):
        super().__init__()
        self._emit = emit
        self._is_active = is_active
        self._swallower = KeySwallower(is_active)

    def start(self) -> None:
        app = QApplication.instance()
        app.installNativeEventFilter(self)
        app.installEventFilter(self._swallower)

    def nativeEventFilter(self, event_type, message):
        if bytes(event_type) != b"mac_generic_NSEvent" or not self._is_active():
            return False, 0
        event = int(message)
        kind = _type(event)
        if kind in (KEY_DOWN, KEY_UP):
            repeat = kind == KEY_DOWN and _is_repeat(event)
            self._key(event, kind == KEY_DOWN, repeat)
            return not _flags(event) & COMMAND, 0  # Cmd+Q usw. weiter erlauben
        if kind == FLAGS_CHANGED:
            kvk = _key_code(event)
            bit = MODIFIER_BITS.get(kvk, 0)
            # Die Feststelltaste meldet nur das Umschalten: als Impuls werten.
            self._key(event, None if kvk == KVK_CAPS_LOCK else bool(_flags(event) & bit))
        elif kind == SYSTEM_DEFINED and _subtype(event) == 8:
            data = _data1(event)
            number, state = data >> 16 & 0xFFFF, data >> 8 & 0xFF
            self._emit(KeyEvent(
                source="system", raw=f"NX {number:02X}", code=MEDIA_KEYS.get(number),
                pressed=state == 0x0A, details=f"data1 {data & 0xFFFFFFFF:08X}",
                repeat=state == 0x0A and bool(data & 1),
            ))
        return False, 0

    def _key(self, event: int, pressed: bool | None, repeat: bool = False) -> None:
        kvk = _key_code(event)
        self._emit(KeyEvent(
            source="system", raw=f"{kvk:02X}", code=keycodes.from_mac_kvk(kvk, _is_iso()),
            pressed=pressed, details=f"Flags {_flags(event):X}", repeat=repeat,
        ))


# --- IOKit HID ---------------------------------------------------------------

_cf_string = _bind(cf, "CFStringCreateWithCString", c_void_p, c_void_p, c_char_p, c_uint32)
_cf_string_get = _bind(cf, "CFStringGetCString", c_bool, c_void_p, c_char_p, c_long, c_uint32)
_cf_number = _bind(cf, "CFNumberCreate", c_void_p, c_void_p, c_long, c_void_p)
_cf_number_get = _bind(cf, "CFNumberGetValue", c_bool, c_void_p, c_long, c_void_p)
_cf_dict = _bind(
    cf, "CFDictionaryCreateMutable", c_void_p, c_void_p, c_long, c_void_p, c_void_p)
_cf_dict_set = _bind(cf, "CFDictionarySetValue", None, c_void_p, c_void_p, c_void_p)
_cf_array = _bind(cf, "CFArrayCreateMutable", c_void_p, c_void_p, c_long, c_void_p)
_cf_array_add = _bind(cf, "CFArrayAppendValue", None, c_void_p, c_void_p)
_cf_release = _bind(cf, "CFRelease", None, c_void_p)
_cf_type = _bind(cf, "CFGetTypeID", c_ulong, c_void_p)
_cf_string_type = _bind(cf, "CFStringGetTypeID", c_ulong)
_cf_number_type = _bind(cf, "CFNumberGetTypeID", c_ulong)
_main_loop = _bind(cf, "CFRunLoopGetMain", c_void_p)
_set_count = _bind(cf, "CFSetGetCount", c_long, c_void_p)
_set_values = _bind(cf, "CFSetGetValues", None, c_void_p, c_void_p)

_hid_create = _bind(iokit, "IOHIDManagerCreate", c_void_p, c_void_p, c_uint32)
_hid_match = _bind(iokit, "IOHIDManagerSetDeviceMatchingMultiple", None, c_void_p, c_void_p)
_hid_schedule = _bind(
    iokit, "IOHIDManagerScheduleWithRunLoop", None, c_void_p, c_void_p, c_void_p)
_hid_unschedule = _bind(
    iokit, "IOHIDManagerUnscheduleFromRunLoop", None, c_void_p, c_void_p, c_void_p)
_hid_open = _bind(iokit, "IOHIDManagerOpen", c_int32, c_void_p, c_uint32)
_hid_close = _bind(iokit, "IOHIDManagerClose", c_int32, c_void_p, c_uint32)
_hid_devices = _bind(iokit, "IOHIDManagerCopyDevices", c_void_p, c_void_p)
_hid_callback = _bind(
    iokit, "IOHIDManagerRegisterInputValueCallback", None, c_void_p, c_void_p, c_void_p)
_hid_property = _bind(iokit, "IOHIDDeviceGetProperty", c_void_p, c_void_p, c_void_p)
_hid_conforms = _bind(iokit, "IOHIDDeviceConformsTo", c_bool, c_void_p, c_uint32, c_uint32)
_value_element = _bind(iokit, "IOHIDValueGetElement", c_void_p, c_void_p)
_value_length = _bind(iokit, "IOHIDValueGetLength", c_long, c_void_p)
_value_integer = _bind(iokit, "IOHIDValueGetIntegerValue", c_long, c_void_p)
_element_page = _bind(iokit, "IOHIDElementGetUsagePage", c_uint32, c_void_p)
_element_usage = _bind(iokit, "IOHIDElementGetUsage", c_uint32, c_void_p)
_element_device = _bind(iokit, "IOHIDElementGetDevice", c_void_p, c_void_p)
_check_access = _bind(iokit, "IOHIDCheckAccess", c_uint32, c_uint32)
_request_access = _bind(iokit, "IOHIDRequestAccess", c_bool, c_uint32)

LISTEN, GRANTED = 1, 0
UTF8, SINT32 = 0x08000100, 3
CALLBACK = ctypes.CFUNCTYPE(None, c_void_p, c_int32, c_void_p, c_void_p)


def _global(library, name: str) -> c_void_p:
    return c_void_p.in_dll(library, name)


def _string(text: str) -> int:
    return _cf_string(None, text.encode(), UTF8)


def _property(device: int, name: str):
    key = _string(name)
    value = _hid_property(device, key)
    _cf_release(key)
    if not value:
        return None
    if _cf_type(value) == _cf_number_type():
        number = c_int32()
        _cf_number_get(value, SINT32, ctypes.byref(number))
        return number.value
    if _cf_type(value) == _cf_string_type():
        buffer = ctypes.create_string_buffer(256)
        return buffer.value.decode() if _cf_string_get(value, buffer, 256, UTF8) else None
    return None


def _matching(rules: list[dict[str, int]]) -> int:
    array = _cf_array(None, 0, ctypes.addressof(_global(cf, "kCFTypeArrayCallBacks")))
    for rule in rules:
        entry = _cf_dict(
            None, 0,
            ctypes.addressof(_global(cf, "kCFTypeDictionaryKeyCallBacks")),
            ctypes.addressof(_global(cf, "kCFTypeDictionaryValueCallBacks")),
        )
        for name, value in rule.items():
            key = _string(name)
            number = _cf_number(None, SINT32, ctypes.byref(c_int32(value)))
            _cf_dict_set(entry, key, number)
            _cf_release(key)
            _cf_release(number)
        _cf_array_add(array, entry)
        _cf_release(entry)
    return array


class DeviceCapture:
    def __init__(self, emit, is_active):
        self._emit = emit
        self._is_active = is_active
        self._manager = None
        self._devices: dict[int, DeviceInfo] = {}
        self._keyboards: dict[str, DeviceInfo] = {}
        self._callback = CALLBACK(self._on_value)  # Referenz halten

    def start(self) -> None:
        if _check_access(LISTEN) != GRANTED and not _request_access(LISTEN):
            raise DeviceError("permission")
        self._manager = _hid_create(None, 0)
        rules = [
            {"DeviceUsagePage": 0x01, "DeviceUsage": 0x06},
            {"DeviceUsagePage": 0x0C, "DeviceUsage": 0x01},
        ] + [{"VendorID": v, "ProductID": p} for v, p in KNOWN_DEVICES]
        array = _matching(rules)
        _hid_match(self._manager, array)
        _cf_release(array)
        _hid_callback(self._manager, self._callback, None)
        _hid_schedule(self._manager, _main_loop(), _global(cf, "kCFRunLoopCommonModes"))
        result = _hid_open(self._manager, 0)
        self._read_devices()
        # Einzelne Geräte dürfen fehlen, etwa die gesperrte interne Tastatur.
        if result and not self._keyboards:
            self.stop()
            raise DeviceError("failed", f"IOHIDManagerOpen {result & 0xFFFFFFFF:08X}")

    def stop(self) -> None:
        if self._manager:
            _hid_callback(self._manager, None, None)
            _hid_unschedule(self._manager, _main_loop(), _global(cf, "kCFRunLoopCommonModes"))
            _hid_close(self._manager, 0)
            _cf_release(self._manager)
            self._manager = None

    def devices(self) -> list[DeviceInfo]:
        return list(self._keyboards.values())

    def _read_devices(self) -> None:
        items = _hid_devices(self._manager)
        if not items:
            return
        values = (c_void_p * _set_count(items))()
        _set_values(items, values)
        for device in values:
            info = self._device(device)
            if _hid_conforms(device, 1, 6):
                self._keyboards.setdefault(info.id, info)
        _cf_release(items)

    def _device(self, device: int) -> DeviceInfo:
        if device not in self._devices:
            self._devices[device] = DeviceInfo(
                _property(device, "VendorID") or 0,
                _property(device, "ProductID") or 0,
                _property(device, "Product") or "",
            )
        return self._devices[device]

    def _on_value(self, _context, _result, _sender, value) -> None:
        # Der HID-Manager liefert auch Eingaben für andere Programme: verwerfen.
        if not self._is_active() or _value_length(value) > 8:
            return
        element = _value_element(value)
        page, usage = _element_page(element), _element_usage(element)
        number = _value_integer(value)
        info = self._device(_element_device(element))
        code = keycodes.from_hid(page, usage)
        raw = f"Usage {page:02X}:{usage:02X}"
        if code or page in (0x07, 0x0C):
            # 0x00-0x03 und 0xFFFFFFFF sind Statuswerte des Tastenfelds.
            if (page == 0x07 and usage < 4) or usage in (0, 0xFFFFFFFF):
                return
            self._emit(KeyEvent(
                "device", raw, code, number != 0, f"Wert {number}", info))
        elif number and (page >= 0xFF00 or (info.vendor, info.product) in KNOWN_DEVICES):
            self._emit(KeyEvent("device", f"{raw} = {number}", None, None, "", info))
