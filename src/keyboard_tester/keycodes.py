"""Übersetzung der Rohcodes aller Systeme in einheitliche Tastennamen.

Die Namen folgen dem Web-Standard "UI Events KeyboardEvent code Values".
Sie bezeichnen die Position der Taste, nicht das aufgedruckte Zeichen:
"KeyY" ist auf einer deutschen Tastatur mit Z beschriftet.
"""

# Name | HID-Usage (Seite 0x07) | Windows Scancode Set 1 | Linux evdev | macOS kVK
# Windows, HID und macOS hexadezimal, evdev dezimal, "-" = nicht vorhanden.
_TABLE = """
Escape 29 01 1 35
Digit1 1E 02 2 12
Digit2 1F 03 3 13
Digit3 20 04 4 14
Digit4 21 05 5 15
Digit5 22 06 6 17
Digit6 23 07 7 16
Digit7 24 08 8 1A
Digit8 25 09 9 1C
Digit9 26 0A 10 19
Digit0 27 0B 11 1D
Minus 2D 0C 12 1B
Equal 2E 0D 13 18
Backspace 2A 0E 14 33
Tab 2B 0F 15 30
KeyQ 14 10 16 0C
KeyW 1A 11 17 0D
KeyE 08 12 18 0E
KeyR 15 13 19 0F
KeyT 17 14 20 11
KeyY 1C 15 21 10
KeyU 18 16 22 20
KeyI 0C 17 23 22
KeyO 12 18 24 1F
KeyP 13 19 25 23
BracketLeft 2F 1A 26 21
BracketRight 30 1B 27 1E
Enter 28 1C 28 24
ControlLeft E0 1D 29 3B
KeyA 04 1E 30 00
KeyS 16 1F 31 01
KeyD 07 20 32 02
KeyF 09 21 33 03
KeyG 0A 22 34 05
KeyH 0B 23 35 04
KeyJ 0D 24 36 26
KeyK 0E 25 37 28
KeyL 0F 26 38 25
Semicolon 33 27 39 29
Quote 34 28 40 27
Backquote 35 29 41 32
ShiftLeft E1 2A 42 38
Backslash 31 2B 43 2A
KeyZ 1D 2C 44 06
KeyX 1B 2D 45 07
KeyC 06 2E 46 08
KeyV 19 2F 47 09
KeyB 05 30 48 0B
KeyN 11 31 49 2D
KeyM 10 32 50 2E
Comma 36 33 51 2B
Period 37 34 52 2F
Slash 38 35 53 2C
ShiftRight E5 36 54 3C
NumpadMultiply 55 37 55 43
AltLeft E2 38 56 3A
Space 2C 39 57 31
CapsLock 39 3A 58 39
F1 3A 3B 59 7A
F2 3B 3C 60 78
F3 3C 3D 61 63
F4 3D 3E 62 76
F5 3E 3F 63 60
F6 3F 40 64 61
F7 40 41 65 62
F8 41 42 66 64
F9 42 43 67 65
F10 43 44 68 6D
NumLock 53 E045 69 47
ScrollLock 47 46 70 -
Numpad7 5F 47 71 59
Numpad8 60 48 72 5B
Numpad9 61 49 73 5C
NumpadSubtract 56 4A 74 4E
Numpad4 5C 4B 75 56
Numpad5 5D 4C 76 57
Numpad6 5E 4D 77 58
NumpadAdd 57 4E 78 45
Numpad1 59 4F 79 53
Numpad2 5A 50 80 54
Numpad3 5B 51 81 55
Numpad0 62 52 82 52
NumpadDecimal 63 53 83 41
IntlBackslash 64 56 86 0A
F11 44 57 87 67
F12 45 58 88 6F
IntlRo 87 73 89 5E
Convert 8A 79 92 -
KanaMode 88 70 93 -
NonConvert 8B 7B 94 -
NumpadEnter 58 E01C 96 4C
ControlRight E4 E01D 97 3E
NumpadDivide 54 E035 98 4B
PrintScreen 46 E037 99 -
AltRight E6 E038 100 3D
Home 4A E047 102 73
ArrowUp 52 E048 103 7E
PageUp 4B E049 104 74
ArrowLeft 50 E04B 105 7B
ArrowRight 4F E04D 106 7C
End 4D E04F 107 77
ArrowDown 51 E050 108 7D
PageDown 4E E051 109 79
Insert 49 E052 110 72
Delete 4C E053 111 75
AudioVolumeMute 7F E020 113 4A
AudioVolumeDown 81 E02E 114 49
AudioVolumeUp 80 E030 115 48
Power 66 E05E 116 7F
NumpadEqual 67 59 117 51
Pause 48 E046 119 -
NumpadComma 85 7E 121 5F
Lang1 90 72 122 68
Lang2 91 71 123 66
IntlYen 89 7D 124 5D
MetaLeft E3 E05B 125 37
MetaRight E7 E05C 126 36
ContextMenu 65 E05D 127 6E
F13 68 64 183 69
F14 69 65 184 6B
F15 6A 66 185 71
F16 6B 67 186 6A
F17 6C 68 187 40
F18 6D 69 188 4F
F19 6E 6A 189 50
F20 6F 6B 190 5A
F21 70 6C 191 -
F22 71 6D 192 -
F23 72 6E 193 -
F24 73 76 194 -
Fn - - 464 3F
Sleep - E05F 142 -
WakeUp - E063 143 -
MediaTrackNext - E019 163 -
MediaTrackPrevious - E010 165 -
MediaStop - E024 166 -
MediaPlayPause - E022 164 -
MediaSelect - E06D 226 -
LaunchMail - E06C 155 -
LaunchApp1 - E06B 157 -
LaunchApp2 - E021 140 -
BrowserBack - E06A 158 -
BrowserForward - E069 159 -
BrowserStop - E068 128 -
BrowserRefresh - E067 173 -
BrowserHome - E032 172 -
BrowserSearch - E065 217 -
BrowserFavorites - E066 156 -
BrightnessDown - - 224 -
BrightnessUp - - 225 -
Eject - - 161 -
"""

HID_KEYBOARD: dict[int, str] = {}
WIN_SCANCODE: dict[int, str] = {}
EVDEV: dict[int, str] = {}
MAC_KVK: dict[int, str] = {}

for _line in _TABLE.split("\n"):
    if not _line:
        continue
    _name, _hid, _win, _ev, _mac = _line.split()
    for _target, _value, _base in (
        (HID_KEYBOARD, _hid, 16),
        (WIN_SCANCODE, _win, 16),
        (EVDEV, _ev, 10),
        (MAC_KVK, _mac, 16),
    ):
        if _value != "-":
            _number = int(_value, _base)
            if _number in _target:
                raise ValueError(f"Doppelter Code {_value} bei {_name}")
            _target[_number] = _name

ALL_CODES = frozenset(line.split()[0] for line in _TABLE.split("\n") if line)

# Zweite Schreibweisen derselben Taste
HID_KEYBOARD[0x32] = "Backslash"  # Non-US "#", die Taste links neben dem ISO-Enter
WIN_SCANCODE[0x54] = "PrintScreen"  # Alt+Druck

# HID-Seite 0x0C (Consumer): Medientasten und Lautstärkeräder
HID_CONSUMER = {
    0x6F: "BrightnessUp",
    0x70: "BrightnessDown",
    0xB5: "MediaTrackNext",
    0xB6: "MediaTrackPrevious",
    0xB7: "MediaStop",
    0xB8: "Eject",
    0xCD: "MediaPlayPause",
    0xE2: "AudioVolumeMute",
    0xE9: "AudioVolumeUp",
    0xEA: "AudioVolumeDown",
    0x183: "MediaSelect",
    0x18A: "LaunchMail",
    0x192: "LaunchApp2",
    0x194: "LaunchApp1",
    0x221: "BrowserSearch",
    0x223: "BrowserHome",
    0x224: "BrowserBack",
    0x225: "BrowserForward",
    0x226: "BrowserStop",
    0x227: "BrowserRefresh",
    0x22A: "BrowserFavorites",
}
# HID-Seite 0x01 (Generic Desktop): Systemtasten
HID_SYSTEM = {0x81: "Power", 0x82: "Sleep", 0x83: "WakeUp"}

# Windows meldet Medientasten oft ohne Scancode, nur mit virtuellem Tastencode.
WIN_VK = {
    0xA6: "BrowserBack",
    0xA7: "BrowserForward",
    0xA8: "BrowserRefresh",
    0xA9: "BrowserStop",
    0xAA: "BrowserSearch",
    0xAB: "BrowserFavorites",
    0xAC: "BrowserHome",
    0xAD: "AudioVolumeMute",
    0xAE: "AudioVolumeDown",
    0xAF: "AudioVolumeUp",
    0xB0: "MediaTrackNext",
    0xB1: "MediaTrackPrevious",
    0xB2: "MediaStop",
    0xB3: "MediaPlayPause",
    0xB4: "LaunchMail",
    0xB5: "MediaSelect",
    0xB6: "LaunchApp1",
    0xB7: "LaunchApp2",
}

# macOS meldet diese PC-Tasten als F13 bis F15.
MAC_PC_ALIASES = {"F13": "PrintScreen", "F14": "ScrollLock", "F15": "Pause"}


def from_hid(page: int, usage: int) -> str | None:
    """HID-Usage in einen Tastennamen übersetzen."""
    if page == 0x07:
        return HID_KEYBOARD.get(usage)
    if page == 0x0C:
        return HID_CONSUMER.get(usage)
    if page == 0x01:
        return HID_SYSTEM.get(usage)
    if page == 0xFF and usage == 0x03:  # Apple Fn
        return "Fn"
    return None


def from_win_message(scancode: int, extended: bool, vk: int) -> str | None:
    """WM_KEYDOWN/WM_KEYUP übersetzen.

    Fensternachrichten vertauschen gegenüber der Hardware NumLock und Pause:
    NumLock kommt mit Extended-Bit, Pause ohne.
    """
    if scancode == 0:
        return WIN_VK.get(vk)
    if scancode == 0x45:
        return "NumLock" if extended else "Pause"
    if scancode == 0x36:  # rechte Umschalttaste, Extended-Bit je nach Windows-Version
        return "ShiftRight"
    return WIN_SCANCODE.get(scancode | (0xE000 if extended else 0)) or WIN_VK.get(vk)


def from_win_rawinput(make: int, e0: bool, e1: bool, vk: int) -> tuple[str | None, bool]:
    """WM_INPUT übersetzen. Rückgabe: (Taste, ignorieren)."""
    if make == 0xFF:  # Pufferüberlauf der Tastatur
        return None, True
    if e1:  # Pause sendet E1 1D 45, Windows macht daraus zwei Ereignisse
        return ("Pause", False) if make == 0x1D else (None, True)
    if e0 and make in (0x2A, 0x36):  # künstliche Umschalttaste bei Navigationstasten
        return None, True
    if make == 0x45:
        if vk == 0x13:
            return "Pause", False
        return (None, True) if vk == 0xFF else ("NumLock", False)
    if make == 0:
        return WIN_VK.get(vk), False
    return WIN_SCANCODE.get(make | (0xE000 if e0 else 0)) or WIN_VK.get(vk), False


def from_mac_kvk(kvk: int, iso: bool) -> str | None:
    """macOS vertauscht auf ISO-Tastaturen die Codes 0x0A und 0x32."""
    if iso and kvk in (0x0A, 0x32):
        kvk = 0x3C - kvk
    return MAC_KVK.get(kvk)
