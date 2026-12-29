"""Tastaturmodelle (Position der Tasten) und Beschriftungen.

Neue Tastatur hinzufügen: siehe docs/TASTATUR-HINZUFUEGEN.md.
Alle Maße sind in Tasteneinheiten, eine Buchstabentaste ist 1 x 1.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Key:
    code: str
    x: float
    y: float
    w: float = 1.0
    h: float = 1.0
    iso_enter: bool = False
    special: bool = False  # Zusatztaste ohne genormten Code, zählt nicht zur Pflicht


@dataclass(frozen=True)
class Keyboard:
    id: str
    name: str
    keys: tuple[Key, ...]
    labels: dict[str, str] = field(default_factory=dict)

    @property
    def codes(self) -> frozenset[str]:
        return frozenset(k.code for k in self.keys)

    @property
    def size(self) -> tuple[float, float]:
        return max(k.x + k.w for k in self.keys), max(k.y + k.h for k in self.keys)


def _row(y: float, x: float, spec: str) -> list[Key]:
    """Tasten nebeneinander setzen: "Tab:1.5 KeyQ _:0.25" (Name:Breite, _ = Lücke)."""
    keys = []
    for part in spec.split():
        code, _, width = part.partition(":")
        w = float(width or 1)
        if code != "_":
            keys.append(Key(code, round(x, 3), y, w))
        x += w
    return keys


def _function_row(y: float) -> list[Key]:
    return _row(y, 0, "Escape _ F1 F2 F3 F4 _:0.5 F5 F6 F7 F8 _:0.5 F9 F10 F11 F12")


def _main_block(y: float, iso: bool, bottom: str) -> list[Key]:
    digits = " ".join(f"Digit{n}" for n in "1234567890")
    keys = _row(y, 0, f"Backquote {digits} Minus Equal Backspace:2")
    top = "Tab:1.5 KeyQ KeyW KeyE KeyR KeyT KeyY KeyU KeyI KeyO KeyP BracketLeft BracketRight"
    home = "CapsLock:1.75 KeyA KeyS KeyD KeyF KeyG KeyH KeyJ KeyK KeyL Semicolon Quote"
    low = "KeyZ KeyX KeyC KeyV KeyB KeyN KeyM Comma Period Slash ShiftRight:2.75"
    if iso:
        keys += _row(y + 1, 0, top)
        keys.append(Key("Enter", 13.5, y + 1, 1.5, 2, iso_enter=True))
        keys += _row(y + 2, 0, home + " Backslash")
        keys += _row(y + 3, 0, "ShiftLeft:1.25 IntlBackslash " + low)
    else:
        keys += _row(y + 1, 0, top + " Backslash:1.5")
        keys += _row(y + 2, 0, home + " Enter:2.25")
        keys += _row(y + 3, 0, "ShiftLeft:2.25 " + low)
    return keys + _row(y + 4, 0, bottom)


def _nav_block(y: float, first: str = "Insert") -> list[Key]:
    return (
        _row(y, 15.25, f"{first} Home PageUp")
        + _row(y + 1, 15.25, "Delete End PageDown")
        + _row(y + 3, 16.25, "ArrowUp")
        + _row(y + 4, 15.25, "ArrowLeft ArrowDown ArrowRight")
    )


def _numpad(y: float) -> list[Key]:
    return (
        _row(y, 18.5, "NumLock NumpadDivide NumpadMultiply NumpadSubtract")
        + _row(y + 1, 18.5, "Numpad7 Numpad8 Numpad9")
        + [Key("NumpadAdd", 21.5, y + 1, 1, 2)]
        + _row(y + 2, 18.5, "Numpad4 Numpad5 Numpad6")
        + _row(y + 3, 18.5, "Numpad1 Numpad2 Numpad3")
        + [Key("NumpadEnter", 21.5, y + 3, 1, 2)]
        + _row(y + 4, 18.5, "Numpad0:2 NumpadDecimal")
    )


PC_BOTTOM = (
    "ControlLeft:1.25 MetaLeft:1.25 AltLeft:1.25 Space:6.25 "
    "AltRight:1.25 MetaRight:1.25 ContextMenu:1.25 ControlRight:1.25"
)
SYSTEM_KEYS = "PrintScreen ScrollLock Pause"


def _full(iso: bool, top: float = 0.0, bottom: str = PC_BOTTOM) -> list[Key]:
    return (
        _function_row(top)
        + _row(top, 15.25, SYSTEM_KEYS)
        + _main_block(top + 1.25, iso, bottom)
        + _nav_block(top + 1.25)
        + _numpad(top + 1.25)
    )


def full(iso: bool) -> Keyboard:
    return Keyboard("full", "Standard 100 %", tuple(_full(iso)))


def tkl(iso: bool) -> Keyboard:
    keys = (
        _function_row(0)
        + _row(0, 15.25, SYSTEM_KEYS)
        + _main_block(1.25, iso, PC_BOTTOM)
        + _nav_block(1.25)
    )
    return Keyboard("tkl", "Standard 80 % (TKL)", tuple(keys))


def compact(iso: bool) -> Keyboard:
    keys = _main_block(0, iso, PC_BOTTOM)
    keys = [Key("Escape", 0, 0) if k.code == "Backquote" else k for k in keys]
    return Keyboard("compact", "Standard 60 %", tuple(keys))


def apple(iso: bool) -> Keyboard:
    bottom = (
        "ControlLeft:1.5 AltLeft:1.25 MetaLeft:1.5 Space:6.5 "
        "MetaRight:1.5 AltRight:1.25 ControlRight:1.5"
    )
    y = 1.25
    keys = (
        _function_row(0)
        + _row(0, 15.25, "F13 F14 F15")
        + _row(0, 18.5, "F16 F17 F18 F19")
        + _main_block(y, iso, bottom)
        + _nav_block(y, first="Fn")
        + _row(y, 18.5, "NumLock NumpadEqual NumpadDivide NumpadMultiply")
        + _row(y + 1, 18.5, "Numpad7 Numpad8 Numpad9 NumpadSubtract")
        + _row(y + 2, 18.5, "Numpad4 Numpad5 Numpad6 NumpadAdd")
        + _row(y + 3, 18.5, "Numpad1 Numpad2 Numpad3")
        + [Key("NumpadEnter", 21.5, y + 3, 1, 2)]
        + _row(y + 4, 18.5, "Numpad0:2 NumpadDecimal")
    )
    labels = {
        "ControlLeft": "⌃", "ControlRight": "⌃", "AltLeft": "⌥", "AltRight": "⌥",
        "MetaLeft": "⌘", "MetaRight": "⌘", "NumLock": "Clear", "Delete": "⌦",
        "Home": "↖", "End": "↘", "PageUp": "⇞", "PageDown": "⇟",
    }
    return Keyboard("apple", "Apple mit Ziffernblock", tuple(keys), labels)


def osmium(iso: bool) -> Keyboard:
    """Gigabyte Aivia Osmium: fünf G-Tasten, zwei Räder, Aivia-Profiltaste."""
    top = 1.5
    bottom = PC_BOTTOM.replace("MetaRight", "Fn")
    keys = [
        Key(k.code, k.x, k.y, k.w, k.h, k.iso_enter, special=k.code == "Fn")
        for k in _full(iso, top, bottom)
    ]
    extras = [Key(f"Special:G{n}", 1 + n, 0, special=True) for n in range(1, 6)]
    extras += [
        Key("Special:LightDown", 8, 0, 1.1, special=True),
        Key("Special:LightUp", 9.1, 0, 1.1, special=True),
        Key("AudioVolumeDown", 11, 0, 1.1, special=True),
        Key("AudioVolumeUp", 12.1, 0, 1.1, special=True),
        Key("Special:Aivia", 18.5, 0, 4, 1, special=True),
    ]
    labels = {
        "Special:LightDown": "☀ −", "Special:LightUp": "☀ +",
        "AudioVolumeDown": "Vol −", "AudioVolumeUp": "Vol +", "Special:Aivia": "Aivia",
    }
    return Keyboard("osmium", "Gigabyte Aivia Osmium", tuple(extras + keys), labels)


KEYBOARDS = {
    "full": full, "tkl": tkl, "compact": compact, "apple": apple, "osmium": osmium,
}

# Tastaturen, die anhand von USB-Hersteller- und Produktnummer erkannt werden
KNOWN_DEVICES = {(0x1044, 0x7A03): "osmium"}


# --- Beschriftungen ---------------------------------------------------------
# Je Taste: normal, mit Umschalt, mit AltGr

_US = {
    "Backquote": "` ~", "Digit1": "1 !", "Digit2": "2 @", "Digit3": "3 #", "Digit4": "4 $",
    "Digit5": "5 %", "Digit6": "6 ^", "Digit7": "7 &", "Digit8": "8 *", "Digit9": "9 (",
    "Digit0": "0 )", "Minus": "- _", "Equal": "= +", "BracketLeft": "[ {",
    "BracketRight": "] }", "Backslash": "\\ |", "Semicolon": "; :", "Quote": "' \"",
    "Comma": ", <", "Period": ". >", "Slash": "/ ?", "IntlBackslash": "\\ |",
}
_UK = _US | {
    "Backquote": "` ¬ ¦", "Digit2": '2 "', "Digit3": "3 £", "Digit4": "4 $ €",
    "Quote": "' @", "Backslash": "# ~",
}
_DE = {
    "Backquote": "^ °", "Digit1": "1 !", "Digit2": '2 " ²', "Digit3": "3 § ³", "Digit4": "4 $",
    "Digit5": "5 %", "Digit6": "6 &", "Digit7": "7 / {", "Digit8": "8 ( [", "Digit9": "9 ) ]",
    "Digit0": "0 = }", "Minus": "ß ? \\", "Equal": "´ `", "KeyQ": "Q  @", "KeyE": "E  €",
    "KeyM": "M  µ", "KeyY": "Z", "KeyZ": "Y", "BracketLeft": "Ü", "BracketRight": "+ * ~",
    "Semicolon": "Ö", "Quote": "Ä", "Backslash": "# '", "IntlBackslash": "< > |",
    "Comma": ", ;", "Period": ". :", "Slash": "- _",
}
_FR = {
    "Backquote": "²", "Digit1": "& 1", "Digit2": "é 2 ~", "Digit3": '" 3 #', "Digit4": "' 4 {",
    "Digit5": "( 5 [", "Digit6": "- 6 |", "Digit7": "è 7 `", "Digit8": "_ 8 \\",
    "Digit9": "ç 9 ^", "Digit0": "à 0 @", "Minus": ") ° ]", "Equal": "= + }",
    "KeyQ": "A", "KeyW": "Z", "KeyE": "E  €", "KeyA": "Q", "KeyZ": "W",
    "BracketLeft": "^ ¨", "BracketRight": "$ £ ¤", "Semicolon": "M", "Quote": "ù %",
    "Backslash": "* µ", "IntlBackslash": "< >", "KeyM": ", ?", "Comma": "; .",
    "Period": ": /", "Slash": "! §",
}

_NAMES_EN = {
    "Escape": "Esc", "Backspace": "⌫", "Tab": "Tab ⇥", "CapsLock": "Caps ⇪", "Enter": "↵",
    "ShiftLeft": "⇧ Shift", "ShiftRight": "⇧ Shift", "ControlLeft": "Ctrl",
    "ControlRight": "Ctrl", "AltLeft": "Alt", "AltRight": "Alt", "MetaLeft": "Win",
    "MetaRight": "Win", "ContextMenu": "Menu", "Space": "", "PrintScreen": "PrtSc",
    "ScrollLock": "Scroll", "Pause": "Pause", "Insert": "Ins", "Delete": "Del", "Home": "Home",
    "End": "End", "PageUp": "PgUp", "PageDown": "PgDn", "ArrowUp": "↑", "ArrowDown": "↓",
    "ArrowLeft": "←", "ArrowRight": "→", "NumLock": "Num", "NumpadDivide": "/",
    "NumpadMultiply": "*", "NumpadSubtract": "−", "NumpadAdd": "+", "NumpadEnter": "↵",
    "NumpadDecimal": ".", "NumpadEqual": "=", "NumpadComma": ",", "AudioVolumeUp": "Vol +",
    "AudioVolumeDown": "Vol −", "AudioVolumeMute": "Mute", "MediaPlayPause": "Play",
    "MediaTrackNext": "Next", "MediaTrackPrevious": "Prev", "MediaStop": "Stop",
}
_NAMES_DE = _NAMES_EN | {
    "ShiftLeft": "⇧", "ShiftRight": "⇧ Umschalt", "CapsLock": "⇪ Feststell",
    "ControlLeft": "Strg", "ControlRight": "Strg", "AltRight": "AltGr", "ContextMenu": "Menü",
    "PrintScreen": "Druck", "ScrollLock": "Rollen", "Insert": "Einfg", "Delete": "Entf",
    "Home": "Pos1", "End": "Ende", "PageUp": "Bild↑", "PageDown": "Bild↓",
    "NumpadDecimal": ",",
}
_NAMES_FR = _NAMES_EN | {
    "ShiftLeft": "⇧", "ShiftRight": "⇧ Maj", "CapsLock": "⇪ Verr Maj", "AltRight": "AltGr",
    "PrintScreen": "Impr", "ScrollLock": "Arrêt", "Insert": "Inser", "Delete": "Suppr",
    "Home": "↖", "End": "Fin", "PageUp": "⇞", "PageDown": "⇟",
}


@dataclass(frozen=True)
class Legend:
    id: str
    name: str
    iso: bool
    chars: dict[str, str]
    names: dict[str, str]


LEGENDS = {
    "de": Legend("de", "Deutsch (QWERTZ, ISO)", True, _DE, _NAMES_DE),
    "us": Legend("us", "US (QWERTY, ANSI)", False, _US, _NAMES_EN),
    "uk": Legend("uk", "UK (QWERTY, ISO)", True, _UK, _NAMES_EN | {"AltRight": "AltGr"}),
    "fr": Legend("fr", "Français (AZERTY, ISO)", True, _FR, _NAMES_FR),
}


def build(keyboard_id: str, legend_id: str) -> Keyboard:
    return KEYBOARDS[keyboard_id](LEGENDS[legend_id].iso)


def label(code: str, legend: Legend, keyboard: Keyboard | None = None) -> tuple[str, str, str]:
    """Beschriftung als (normal, Umschalt, AltGr)."""
    if keyboard and code in keyboard.labels:
        return keyboard.labels[code], "", ""
    if code in legend.chars:
        parts = legend.chars[code].split(" ")
        return tuple((parts + ["", "", ""])[:3])
    if code in legend.names:
        return legend.names[code], "", ""
    for prefix in ("Key", "Digit", "Numpad", "Special:"):
        rest = code[len(prefix):]
        if code.startswith(prefix) and rest and (prefix == "Special:" or len(rest) == 1):
            return rest, "", ""
    return code, "", ""


def full_label(code: str, legend: Legend, keyboard: Keyboard | None = None) -> str:
    """Einzeiliger Name für Listen und Protokoll."""
    text = label(code, legend, keyboard)[0]
    if code == "Space":
        return "Leertaste" if legend.id == "de" else "Space"
    if code.startswith("Numpad"):
        return f"Num {text}"
    if code.endswith("Left") and code[:-4] in ("Shift", "Control", "Alt", "Meta"):
        return f"{text} (L)"
    if code.endswith("Right") and code[:-5] in ("Shift", "Control", "Alt", "Meta"):
        return f"{text} (R)"
    return text
