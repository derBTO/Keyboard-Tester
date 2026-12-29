"""Texte der Oberfläche auf Deutsch und Englisch."""

import sys

_TEXTS = {
    # Schlüssel: (Deutsch, Englisch)
    "keyboard": ("Tastatur", "Keyboard"),
    "legend": ("Beschriftung", "Legends"),
    "language": ("Sprache", "Language"),
    "raw_mode": ("Geräte-RAW", "Device RAW"),
    "raw_mode_tip": (
        "Liest zusätzlich die Rohdaten direkt von der Tastatur, auch von Sondertasten.",
        "Also reads raw data straight from the keyboard, including special keys."),
    "device": ("Gerät", "Device"),
    "all_devices": ("Alle Tastaturen", "All keyboards"),
    "reset": ("Zurücksetzen", "Reset"),
    "copy": ("Protokoll kopieren", "Copy log"),
    "copied": ("Protokoll kopiert.", "Log copied."),
    "ready": ("Drücke jede Taste einmal.", "Press every key once."),
    "progress": ("{done} von {total} Tasten geprüft", "{done} of {total} keys tested"),
    "missing": ("Offen: {keys}", "Remaining: {keys}"),
    "more": ("und {n} weitere", "and {n} more"),
    "complete": ("Alle Tasten haben reagiert.", "Every key has responded."),
    "inactive": (
        "Fenster nicht aktiv. Klicke hier hinein, um weiter zu testen.",
        "Window not active. Click here to continue testing."),
    "extras": ("Weitere Signale", "Other signals"),
    "last": ("Letztes Signal", "Last signal"),
    "none": ("noch keins", "none yet"),
    "held": ("Gerade gedrückt: {keys}", "Currently held: {keys}"),
    "held_none": ("Gerade gedrückt: keine Taste", "Currently held: no key"),
    "log": ("Protokoll", "Log"),
    "down": ("gedrückt", "down"),
    "up": ("losgelassen", "up"),
    "pulse": ("Impuls", "pulse"),
    "unknown": ("unbekannt", "unknown"),
    "source_system": ("System", "System"),
    "source_device": ("Gerät", "Device"),
    "tip_done": ("{key}: {n}× gedrückt", "{key}: pressed {n}×"),
    "tip_open": ("{key}: noch nicht gedrückt", "{key}: not pressed yet"),
    "tip_special": (
        "Zusatztaste, zählt nicht mit. Rechtsklick zum Anlernen.",
        "Extra key, not counted. Right-click to teach it."),
    "teach": ("Signal anlernen …", "Teach signal …"),
    "unteach": ("Angelerntes Signal löschen", "Forget taught signal"),
    "forget": ("Diese Taste zurücksetzen", "Reset this key"),
    "teaching": (
        "Betätige jetzt „{key}“ auf der Tastatur. Klick auf die Fläche bricht ab.",
        'Press "{key}" on the keyboard now. Click the board to cancel.'),
    "taught": ("„{key}“ angelernt.", '"{key}" taught.'),
    "teach_conflict": (
        "Dieses Signal gehört schon zur Taste „{key}“. Die Taste lässt sich nicht "
        "getrennt anlernen, das Signal ist aber angekommen.",
        'This signal already belongs to "{key}". The key cannot be taught separately, '
        "but its signal did arrive."),
    "raw_failed_title": ("Geräte-RAW nicht verfügbar", "Device RAW not available"),
    "raw_failed": (
        "Der Test läuft mit den Tastencodes des Systems weiter.\n\n{hint}",
        "The test continues with the system's key codes.\n\n{hint}"),
    "hint_none": ("Es wurde keine Tastatur gefunden.", "No keyboard was found."),
    "hint_failed": ("Meldung des Systems: {detail}", "System message: {detail}"),
}

_PERMISSION = {
    "darwin": (
        "macOS braucht deine Freigabe: Systemeinstellungen > Datenschutz & Sicherheit > "
        "Eingabeüberwachung. Dort Keyboard Tester (oder das Terminal) einschalten und das "
        "Programm neu starten.",
        "macOS needs your permission: System Settings > Privacy & Security > Input Monitoring. "
        "Enable Keyboard Tester (or Terminal) there and restart the program."),
    "linux": (
        "Dein Benutzer darf /dev/input nicht lesen. Freigabe bis zum nächsten Neustart "
        "oder Umstecken:\n\nsudo setfacl -m u:$USER:r /dev/input/event*",
        "Your user may not read /dev/input. To allow it until the next reboot or replug:"
        "\n\nsudo setfacl -m u:$USER:r /dev/input/event*"),
}
_TEXTS["hint_permission"] = _PERMISSION.get(sys.platform, _PERMISSION["linux"])

_language = 0


def set_language(name: str) -> None:
    global _language
    _language = 0 if name == "de" else 1


def tr(key: str, /, **values) -> str:
    text = _TEXTS[key][_language]
    return text.format(**values) if values else text
