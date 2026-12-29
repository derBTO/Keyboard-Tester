# Keyboard Tester

A keyboard tester for Windows, macOS and Linux. The window shows the whole keyboard, and each key turns green once it has been pressed. The raw value that arrives is shown next to it. Made for checking used, repaired or water-damaged keyboards.

**English** | [Deutsch](README.de.md)

Current version: **1.0.1**. See [CHANGELOG.md](CHANGELOG.md) for changes.

![Keyboard Tester with a US layout](docs/screenshot-en.png)

## Features

- Progress and a list of keys that are still missing
- The last raw value in large type, plus a timestamped log you can copy
- "Currently held" shows which keys are held down or stuck
- A counter on every key from the second press on
- Models: standard 100 %, 80 % and 60 %, Apple 100 %, Gigabyte Aivia Osmium
- Legends: German, US, UK, French
- Unknown keys appear under "Other signals"
- User interface in English and German

## Installation

### Ready-made program

Download the file for your system from **Releases**, unpack it and start the program.

| System | File | Start |
|---|---|---|
| Windows 10 (1809 or later) and 11 | `Keyboard-Tester-Windows-x64.zip` | `KeyboardTester.exe` |
| macOS with Apple silicon | `Keyboard-Tester-macOS-Apple-Silicon.zip` | `Keyboard Tester.app` |
| macOS with Intel chip | `Keyboard-Tester-macOS-Intel.zip` | `Keyboard Tester.app` |
| Linux, any distribution with Flatpak | `Keyboard-Tester-Linux-x64.flatpak` | see below |
| Linux without Flatpak (glibc 2.39 or later, e.g. Ubuntu 24.04, Arch, CachyOS) | `Keyboard-Tester-Linux-x64.tar.gz` | `KeyboardTester` |

The Windows and macOS programs are not signed, so the system warns you on first start:

- **Windows:** choose "More info", then "Run anyway".
- **macOS:** open the program once and close the message. Then click "Open Anyway" in System Settings > Privacy & Security.

**Install and start the Flatpak:**

```
flatpak install --user ./Keyboard-Tester-Linux-x64.flatpak
flatpak run io.github.derbto.KeyboardTester
```

If Flatpak is missing, install it on Arch and CachyOS with `sudo pacman -S flatpak`. Flatpak fetches the runtime from Flathub by itself. Device RAW needs Flatpak 1.16 or later.

### From source

You need Python 3.10 or later. Qt is downloaded on first start.

- **Windows:** double-click `start-windows.bat`
- **macOS and Linux:** `./start-mac-linux.sh`

On X11, Qt needs a few system packages for this, on Wayland it does not. Arch and CachyOS: `sudo pacman -S --needed xcb-util-cursor xcb-util-wm xcb-util-keysyms`. Ubuntu and Debian: `sudo apt install libxcb-cursor0`.

## Usage

1. Choose your keyboard and legends.
2. Click into the window and press every key once.
3. Keys that are still missing are listed below the picture.

How to spot faults after a spill:

| What you see | Meaning |
|---|---|
| A key stays grey | No signal arrives. |
| A key stays under "Currently held" | The contact is stuck or shorted. |
| The counter jumps by 2 or more on one press | The contact is bouncing. |
| Another key turns green as well | Two lines are connected, often by moisture. |

Let a wet keyboard dry completely before you plug it in.

## RAW display

| | System | Device RAW |
|---|---|---|
| Source | Key codes the system passes to programs | Raw data from the keyboard |
| Windows | Scan code and VK code | Raw Input, HID reports of special keys. Needs no permission, so it is on by default. |
| Linux | Scan code and keysym | evdev. Needs read access to `/dev/input`. |
| macOS | Virtual key code | IOKit HID. Needs the "Input Monitoring" permission. |

While device RAW is running, only the raw data counts. The system codes stay in the log for comparison. If you have several keyboards, use the "Device" field to test just one of them.

**Permission on Linux:** this command lasts until the next reboot or replug:

```
sudo setfacl -m u:$USER:r /dev/input/event*
```

It also covers the Flatpak. While it applies, all your programs can read keyboard input.

## Gigabyte Aivia Osmium

While device RAW is running, the Osmium is recognised by its USB ID `1044:7A03`. G1 to G5, the wheels and the Aivia key are drawn with dashed lines and do not count towards the progress.

It is not documented which signals G1 to G5 and the Aivia key send. You can teach them:

1. Turn on device RAW.
2. Right-click the key in the picture and choose "Teach signal …".
3. Press the key on the keyboard.

If a G key holds a macro with ordinary letters, those letters light up. The Fn key and the backlight wheel may only work inside the keyboard and send nothing to the computer. The position of the special keys in the picture is approximate.

## Limits

- The system intercepts some keys. The Windows key may open the Start menu and PrtSc the screenshot tool. Click back into the window afterwards.
- Alt+F4 and Cmd shortcuts stay active.
- On macOS, Caps Lock only reports toggling and is shown as a short press.

## Privacy

The program only processes input while its window is active. It writes no input to disk and opens no network connection. The log is kept in memory and is gone after you quit. Only settings and taught signals are saved.

## Development

```
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
pyinstaller packaging/keyboard-tester.spec
```

| Path | Content |
|---|---|
| `src/keyboard_tester/app.py` | Main window |
| `src/keyboard_tester/keyboard_view.py` | Painted keyboard |
| `src/keyboard_tester/layouts.py` | Models and legends |
| `src/keyboard_tester/keycodes.py` | Translation of raw codes |
| `src/keyboard_tester/capture/` | Input for each system |
| `packaging/` | PyInstaller and Flatpak builds |

To add your own keyboard, see [docs/ADDING-A-KEYBOARD.md](docs/ADDING-A-KEYBOARD.md).

**New version:** change the number in `src/keyboard_tester/__init__.py` and `packaging/flatpak/*.metainfo.xml`, update the changelog, then push a tag: `git tag v1.2.3 && git push origin v1.2.3`. GitHub builds the downloads and creates the release.

## License

MIT, see [LICENSE](LICENSE). The downloads include Qt under LGPL-3.0, see [THIRD_PARTY.md](THIRD_PARTY.md). Not affiliated with Gigabyte.
