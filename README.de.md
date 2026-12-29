# Keyboard Tester

Tastaturtester für Windows, macOS und Linux. Das Fenster zeigt die ganze Tastatur, und jede Taste wird grün, sobald sie gedrückt wurde. Daneben steht der Rohwert, der gerade ankommt. Gedacht zum Prüfen gebrauchter, reparierter oder nass gewordener Tastaturen.

[English](README.md) | **Deutsch**

Aktuelle Version: **1.0.1**. Änderungen stehen in [CHANGELOG.md](CHANGELOG.md) (englisch).

![Keyboard Tester mit dem Modell Gigabyte Aivia Osmium](docs/screenshot.png)

## Funktionen

- Fortschritt und Liste der Tasten, die noch fehlen
- Letzter Rohwert in groß, dazu ein Protokoll mit Zeitstempel zum Kopieren
- „Gerade gedrückt“ zeigt, welche Tasten gehalten werden oder klemmen
- Zähler auf jeder Taste ab dem zweiten Druck
- Modelle: Standard 100 %, 80 % und 60 %, Apple 100 %, Gigabyte Aivia Osmium
- Beschriftungen: Deutsch, US, UK, Französisch
- Unbekannte Tasten erscheinen unter „Weitere Signale“
- Oberfläche auf Deutsch und Englisch

## Installation

### Fertiges Programm

Lade unter **Releases** die Datei für dein System, entpacke sie und starte das Programm.

| System | Datei | Start |
|---|---|---|
| Windows 10 (ab 1809) und 11 | `Keyboard-Tester-Windows-x64.zip` | `KeyboardTester.exe` |
| macOS mit Apple-Chip | `Keyboard-Tester-macOS-Apple-Silicon.zip` | `Keyboard Tester.app` |
| macOS mit Intel-Chip | `Keyboard-Tester-macOS-Intel.zip` | `Keyboard Tester.app` |
| Linux, alle Distributionen mit Flatpak | `Keyboard-Tester-Linux-x64.flatpak` | siehe unten |
| Linux ohne Flatpak (ab glibc 2.39, z. B. Ubuntu 24.04, Arch, CachyOS) | `Keyboard-Tester-Linux-x64.tar.gz` | `KeyboardTester` |

Die Programme für Windows und macOS sind nicht signiert, deshalb warnt das System beim ersten Start:

- **Windows:** „Weitere Informationen“ und dann „Trotzdem ausführen“.
- **macOS:** Programm einmal öffnen und die Meldung schließen. Dann unter Systemeinstellungen > Datenschutz & Sicherheit auf „Dennoch öffnen“ klicken.

**Flatpak installieren und starten:**

```
flatpak install --user ./Keyboard-Tester-Linux-x64.flatpak
flatpak run io.github.derbto.KeyboardTester
```

Fehlt Flatpak, installierst du es unter Arch und CachyOS mit `sudo pacman -S flatpak`. Die Laufzeit von Flathub lädt Flatpak selbst nach. Geräte-RAW braucht Flatpak 1.16 oder neuer.

### Aus dem Quelltext

Du brauchst Python 3.10 oder neuer. Beim ersten Start wird Qt heruntergeladen.

- **Windows:** `start-windows.bat` doppelklicken
- **macOS und Linux:** `./start-mac-linux.sh`

Unter X11 braucht Qt dafür einige Systempakete, unter Wayland nicht. Arch und CachyOS: `sudo pacman -S --needed xcb-util-cursor xcb-util-wm xcb-util-keysyms`. Ubuntu und Debian: `sudo apt install libxcb-cursor0`.

## Benutzung

1. Wähle Tastatur und Beschriftung.
2. Klicke ins Fenster und drücke jede Taste einmal.
3. Unter dem Bild steht, welche Tasten noch offen sind.

Defekte nach einem Wasserschaden erkennst du so:

| Anzeige | Bedeutung |
|---|---|
| Taste bleibt grau | Es kommt kein Signal an. |
| Taste steht dauerhaft unter „Gerade gedrückt“ | Der Kontakt klemmt oder hat einen Kurzschluss. |
| Zähler springt bei einem Druck um 2 oder mehr | Der Kontakt prellt. |
| Eine andere Taste wird mit grün | Zwei Leitungen sind verbunden, oft durch Feuchtigkeit. |

Lass eine nasse Tastatur vollständig trocknen, bevor du sie anschließt.

## RAW-Anzeige

| | System | Geräte-RAW |
|---|---|---|
| Quelle | Tastencodes, die das System an Programme gibt | Rohdaten von der Tastatur |
| Windows | Scancode und VK-Code | Raw Input, HID-Reports von Sondertasten. Ohne Freigabe, deshalb vorgewählt. |
| Linux | Scancode und Keysym | evdev. Braucht Leserechte auf `/dev/input`. |
| macOS | Virtueller Tastencode | IOKit HID. Braucht die Freigabe „Eingabeüberwachung“. |

Läuft Geräte-RAW, zählen nur die Rohdaten. Die Systemcodes stehen zum Vergleich im Protokoll. Mit dem Feld „Gerät“ prüfst du bei mehreren Tastaturen nur eine davon.

**Freigabe unter Linux:** Dieser Befehl gilt bis zum nächsten Neustart oder Umstecken:

```
sudo setfacl -m u:$USER:r /dev/input/event*
```

Er gilt auch für das Flatpak. Solange die Freigabe besteht, können alle deine Programme Tastatureingaben mitlesen.

## Gigabyte Aivia Osmium

Bei laufendem Geräte-RAW wird die Osmium an ihrer USB-Kennung `1044:7A03` erkannt. G1 bis G5, die Räder und die Aivia-Taste sind gestrichelt gezeichnet und zählen nicht zum Fortschritt.

Welche Signale G1 bis G5 und die Aivia-Taste senden, ist nicht dokumentiert. Du kannst sie anlernen:

1. Geräte-RAW einschalten.
2. Rechtsklick auf die Taste im Bild, dann „Signal anlernen …“.
3. Die Taste auf der Tastatur drücken.

Liegt auf einer G-Taste ein Makro mit normalen Buchstaben, leuchten diese Buchstaben. Die Fn-Taste und das Rad für die Beleuchtung arbeiten möglicherweise nur innerhalb der Tastatur und senden dann nichts an den Rechner. Die Lage der Sondertasten im Bild ist nur ungefähr.

## Grenzen

- Manche Tasten fängt das System ab. Die Windows-Taste kann das Startmenü öffnen und Druck das Bildschirmfoto. Klicke danach wieder ins Fenster.
- Alt+F4 und Cmd-Kürzel bleiben aktiv.
- Die Feststelltaste meldet unter macOS nur das Umschalten und wird kurz als gedrückt gezeigt.

## Datenschutz

Das Programm wertet Eingaben nur aus, solange sein Fenster aktiv ist. Es speichert keine Eingaben auf der Festplatte und baut keine Netzwerkverbindung auf. Das Protokoll liegt im Arbeitsspeicher und ist nach dem Beenden weg. Gespeichert werden nur Einstellungen und angelernte Signale.

## Entwicklung

```
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
pyinstaller packaging/keyboard-tester.spec
```

| Pfad | Inhalt |
|---|---|
| `src/keyboard_tester/app.py` | Hauptfenster |
| `src/keyboard_tester/keyboard_view.py` | gezeichnete Tastatur |
| `src/keyboard_tester/layouts.py` | Modelle und Beschriftungen |
| `src/keyboard_tester/keycodes.py` | Übersetzung der Rohcodes |
| `src/keyboard_tester/capture/` | Eingabe je System |

Eigene Tastatur ergänzen: [docs/TASTATUR-HINZUFUEGEN.md](docs/TASTATUR-HINZUFUEGEN.md).

**Neue Version:** Nummer in `src/keyboard_tester/__init__.py` und in `packaging/flatpak/*.metainfo.xml` ändern, CHANGELOG ergänzen, dann einen Tag setzen: `git tag v1.2.3 && git push origin v1.2.3`. GitHub baut die Downloads und legt das Release an.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Die fertigen Downloads enthalten Qt unter LGPL-3.0, siehe [THIRD_PARTY.md](THIRD_PARTY.md). Kein Projekt von Gigabyte.
