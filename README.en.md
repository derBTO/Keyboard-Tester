# Keyboard Tester

A keyboard tester for Windows, macOS and Linux. The window shows the whole keyboard, and each key turns green once it has been pressed. The raw value that arrives is shown next to it. [Deutsche Version mit allen Details](README.md)

![Keyboard Tester](docs/screenshot-en.png)

## Install

Download the file for your system from **Releases**, unpack it and start the program. The builds are not signed, so your system warns you on first start.

To run from source you need Python 3.10 or newer:

- **Windows:** double-click `start-windows.bat`
- **macOS and Linux:** `./start-mac-linux.sh`

## Use

1. Choose your keyboard and legends.
2. Click into the window and press every key once.
3. Keys that are still missing are listed below the picture.

A key that stays grey sends no signal. A key that stays under "Currently held" is stuck. A counter that jumps by two or more on one press means the switch is bouncing.

Models: standard 100 %, 80 % and 60 %, Apple with numeric keypad, Gigabyte Aivia Osmium. Legends: German, US, UK, French. Keys missing from the chosen model appear under "Other signals".

## Device RAW

By default the program shows the key codes that the system passes to applications. "Device RAW" also reads the data straight from the keyboard, including special keys.

- **Windows:** Raw Input, no permission needed, on by default
- **macOS:** needs Input Monitoring permission
- **Linux:** needs read access to `/dev/input`, for example `sudo setfacl -m u:$USER:r /dev/input/event*` until the next reboot. While this applies, all your programs can read keyboard input.

Special keys without a known code can be taught: right-click the dashed key and choose "Teach signal …".

## Privacy

Input is only processed while the window is active. No input is written to disk and there is no network connection.

## License

MIT, see [LICENSE](LICENSE). The downloads include Qt under LGPL-3.0, see [THIRD_PARTY.md](THIRD_PARTY.md). Not affiliated with Gigabyte.
