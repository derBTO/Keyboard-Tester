"""Prüft Tabellen, Layouts, Testzustand und Fensterlogik ohne echte Tastatur."""

import os
import sys

if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from keyboard_tester import keycodes, layouts
from keyboard_tester.app import MainWindow
from keyboard_tester.capture.base import DeviceInfo, KeyEvent
from keyboard_tester.state import TestState

OSMIUM = DeviceInfo(0x1044, 0x7A03, "Osmium Interface")


@pytest.fixture
def window(tmp_path):
    QApplication.instance() or QApplication([])
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    for key, value in (("keyboard", "osmium"), ("legend", "de"), ("language", "de")):
        settings.setValue(key, value)
    return MainWindow(settings)


# --- Layouts ---

@pytest.mark.parametrize("keyboard", layouts.KEYBOARDS)
@pytest.mark.parametrize("legend", layouts.LEGENDS)
def test_layout_is_consistent(keyboard, legend):
    model = layouts.build(keyboard, legend)
    codes = [k.code for k in model.keys]
    assert len(codes) == len(set(codes)), "Taste doppelt"
    assert all(c in keycodes.ALL_CODES or c.startswith("Special:") for c in codes)
    for a in model.keys:
        for b in model.keys:
            if a is not b:
                # Der ISO-Enter ist unten links ausgespart, dort sitzt "#".
                ax = a.x + 0.25 if a.iso_enter and b.y > a.y else a.x
                bx = b.x + 0.25 if b.iso_enter and a.y > b.y else b.x
                overlap = (ax < b.x + b.w - 1e-6 and bx < a.x + a.w - 1e-6
                           and a.y < b.y + b.h - 1e-6 and b.y < a.y + a.h - 1e-6)
                assert not overlap, (a, b)


def test_key_counts():
    assert len(layouts.build("full", "de").keys) == 105
    assert len(layouts.build("full", "us").keys) == 104
    assert len(layouts.build("tkl", "de").keys) == 88
    # Osmium: Fn statt rechter Windows-Taste, Sondertasten zählen nicht mit
    assert TestState(layouts.build("osmium", "de")).total == 104


def test_german_legend_swaps_y_and_z():
    german = layouts.LEGENDS["de"]
    assert layouts.label("KeyY", german)[0] == "Z"
    assert layouts.label("KeyZ", german)[0] == "Y"
    assert layouts.label("KeyQ", german) == ("Q", "", "@")


# --- Rohcodes ---

def test_every_pc_key_is_reachable_on_windows_and_linux():
    for legend in layouts.LEGENDS:
        codes = layouts.build("full", legend).codes
        assert codes <= set(keycodes.EVDEV.values())
        assert codes <= set(keycodes.WIN_SCANCODE.values())
        assert codes <= set(keycodes.HID_KEYBOARD.values())
        reachable = set(keycodes.MAC_KVK.values())
        reachable |= {pc for mac, pc in keycodes.MAC_PC_ALIASES.items() if mac in reachable}
        assert codes <= reachable


def test_windows_message_quirks():
    f = keycodes.from_win_message
    assert f(0x45, True, 0x90) == "NumLock"
    assert f(0x45, False, 0x13) == "Pause"
    assert f(0x36, True, 0x10) == "ShiftRight"
    assert f(0x1C, True, 0x0D) == "NumpadEnter"
    assert f(0x52, False, 0x2D) == "Numpad0"
    assert f(0, False, 0xAF) == "AudioVolumeUp"


def test_windows_raw_input_quirks():
    f = keycodes.from_win_rawinput
    assert f(0x45, False, False, 0x90) == ("NumLock", False)
    assert f(0x1D, False, True, 0x13) == ("Pause", False)
    assert f(0x45, False, False, 0xFF) == (None, True)  # zweiter Teil von Pause
    assert f(0x2A, True, False, 0xFF) == (None, True)  # künstliche Umschalttaste
    assert f(0x38, True, False, 0x12) == ("AltRight", False)
    assert f(0x56, False, False, 0xE2) == ("IntlBackslash", False)


def test_mac_iso_swap():
    assert keycodes.from_mac_kvk(0x0A, iso=True) == "Backquote"
    assert keycodes.from_mac_kvk(0x32, iso=True) == "IntlBackslash"
    assert keycodes.from_mac_kvk(0x32, iso=False) == "Backquote"


# --- Fensterlogik ---

def test_key_turns_green_and_is_counted(window):
    window.handle_event(KeyEvent("system", "1E", "KeyA", True))
    assert "KeyA" in window.state.held
    window.handle_event(KeyEvent("system", "1E", "KeyA", True, repeat=True))
    window.handle_event(KeyEvent("system", "1E", "KeyA", False))
    assert window.state.counts == {"KeyA": 1}
    assert not window.state.held
    assert window.last_raw.text() == "1E"
    window.reset()
    assert window.state.done == 0


def test_whole_board_completes(window):
    for key in window.state.keyboard.keys:
        if not key.special:
            window.handle_event(KeyEvent("system", "00", key.code, True))
            window.handle_event(KeyEvent("system", "00", key.code, False))
    assert window.state.done == window.state.total
    assert window.missing_label.text() == "Alle Tasten haben reagiert."


def test_unknown_signal_is_shown_as_extra(window):
    window.handle_event(KeyEvent("device", "HID 04 01", None, None, device=OSMIUM))
    assert len(window.state.extras) == 1


def test_teaching_a_special_key(window):
    signal = KeyEvent("device", "HID 04 01", None, None, device=OSMIUM)
    window._set_teaching("Special:G1")
    window.handle_event(signal)
    assert window.state.counts == {"Special:G1": 1}
    window.reset()
    window.handle_event(signal)
    assert window.state.counts == {"Special:G1": 1}
    assert not window.state.extras


def test_teaching_refuses_signal_of_another_key(window):
    window._set_teaching("Special:G1")
    window.handle_event(KeyEvent("device", "1E", "KeyA", True, device=OSMIUM))
    assert window.state.counts == {}
    assert not window._taught_keys()


def test_device_mode_ignores_system_events(window):
    class Running:
        def stop(self):
            pass

    window.device = Running()
    window.handle_event(KeyEvent("system", "1D", "ControlLeft", True))
    assert window.state.counts == {}
    window.handle_event(KeyEvent("device", "E0 38", "AltRight", True, device=OSMIUM))
    assert window.state.counts == {"AltRight": 1}


def test_layout_change_keeps_results(window):
    window.handle_event(KeyEvent("system", "47", "Numpad7", True))
    window.state.set_keyboard(layouts.build("tkl", "de"))
    assert window.state.extras == ["Numpad7"]
    window.state.set_keyboard(layouts.build("full", "de"))
    assert window.state.extras == []
