# Tastatur oder Beschriftung hinzufügen

[English](ADDING-A-KEYBOARD.md) | **Deutsch**

Alles steht in `src/keyboard_tester/layouts.py`. Eine Tastatur ohne eigenes Modell kannst du trotzdem testen: Tasten, die im gewählten Modell fehlen, erscheinen unter „Weitere Signale“.

## Neues Modell

1. Schreibe eine Funktion, die ein `Keyboard` liefert. Die Maße zählen in Tastenbreiten, eine Buchstabentaste ist 1 × 1.

   ```python
   def mein_modell(iso: bool) -> Keyboard:
       keys = _full(iso) + _row(0, 18.5, "MediaPlayPause MediaStop AudioVolumeMute")
       return Keyboard("mein_modell", "Hersteller Modell", tuple(keys))
   ```

   In `_row(y, x, …)` steht `Name:Breite` für eine Taste und `_:0.5` für eine Lücke.
2. Trage die Funktion in `KEYBOARDS` ein.
3. Optional: Trage USB-Hersteller- und Produktnummer in `KNOWN_DEVICES` ein. Das Programm wählt das Modell dann beim ersten Start selbst, sobald Geräte-RAW läuft. Beide Nummern stehen im Feld „Gerät“.

Die Tastennamen (`KeyA`, `Digit1`, `IntlBackslash` …) bezeichnen die Position und stehen in `keycodes.py`. Tasten ohne genormten Code heißen `Special:Name` und bekommen `special=True`. Sie zählen nicht zum Fortschritt und lassen sich anlernen.

## Neue Beschriftung

Lege ein Wörterbuch wie `_DE` an und trage es in `LEGENDS` ein. Jeder Eintrag enthält bis zu drei Zeichen, getrennt durch Leerzeichen: normal, mit Umschalt, mit AltGr. Ohne Umschalt-Zeichen stehen zwei Leerzeichen, etwa `"E  €"`.

## Prüfen

```
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
```

Die Tests melden doppelte Tasten, Überlappungen und unbekannte Tastennamen.
