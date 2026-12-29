# Adding a keyboard or legends

**English** | [Deutsch](TASTATUR-HINZUFUEGEN.md)

Everything is in `src/keyboard_tester/layouts.py`. You can test a keyboard without its own model too: keys that are missing from the chosen model appear under "Other signals".

## New model

1. Write a function that returns a `Keyboard`. Sizes are in key widths, a letter key is 1 × 1.

   ```python
   def my_model(iso: bool) -> Keyboard:
       keys = _full(iso) + _row(0, 18.5, "MediaPlayPause MediaStop AudioVolumeMute")
       return Keyboard("my_model", "Maker Model", tuple(keys))
   ```

   In `_row(y, x, …)`, `Name:width` is a key and `_:0.5` is a gap.
2. Add the function to `KEYBOARDS`.
3. Optional: add the USB vendor and product ID to `KNOWN_DEVICES`. The program then picks the model by itself on first start, as soon as device RAW is running. Both numbers are shown in the "Device" field.

The key names (`KeyA`, `Digit1`, `IntlBackslash` …) describe the position and are listed in `keycodes.py`. Keys without a standard code are called `Special:Name` and get `special=True`. They do not count towards the progress and can be taught.

## New legends

Create a dictionary like `_DE` and add it to `LEGENDS`. Each entry has up to three characters separated by spaces: plain, with Shift, with AltGr. If there is no Shift character, use two spaces, as in `"E  €"`.

## Check

```
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
```

The tests report duplicate keys, overlaps and unknown key names.
