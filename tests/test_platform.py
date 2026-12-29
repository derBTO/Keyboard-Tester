"""Prüft das Eingabemodul des Systems, auf dem die Tests laufen."""

import os
import struct
import subprocess
import sys
import time

import pytest

from keyboard_tester.capture.base import DeviceInfo


def test_program_starts_and_stops(tmp_path):
    env = os.environ | {"XDG_CONFIG_HOME": str(tmp_path)}
    if sys.platform.startswith("linux"):
        env["QT_QPA_PLATFORM"] = "offscreen"
    result = subprocess.run(
        [sys.executable, "-m", "keyboard_tester", "--selftest"],
        env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="nur Linux")
def test_evdev_decoding():
    from keyboard_tester.capture.linux import EVENT, DeviceCapture

    events = []
    capture = DeviceCapture(events.append, lambda: True)
    osmium = DeviceInfo(0x1044, 0x7A03)
    data = b"".join(EVENT.pack(0, 0, *e) for e in (
        (4, 4, 0x70004), (1, 30, 1), (0, 0, 0), (1, 30, 2), (1, 30, 0), (3, 40, 3)))
    for _, _, *event in EVENT.iter_unpack(data):
        capture.decode(1, osmium, *event)
    assert [(e.raw, e.code, e.pressed, e.repeat) for e in events] == [
        ("KEY 30", "KeyA", True, False),
        ("KEY 30", "KeyA", True, True),
        ("KEY 30", "KeyA", False, False),
        ("ABS 40 = 3", None, None, False),
    ]
    assert events[0].details == "MSC_SCAN 70004"


@pytest.mark.skipif(sys.platform != "win32", reason="nur Windows")
def test_windows_structures():
    import ctypes

    from keyboard_tester.capture import windows

    pointer = struct.calcsize("P")
    assert ctypes.sizeof(windows.RAWINPUTHEADER) == 8 + 2 * pointer
    assert ctypes.sizeof(windows.RAWKEYBOARD) == 16
    assert ctypes.sizeof(windows.RAWMOUSE) == 24
    assert ctypes.sizeof(windows.RID_DEVICE_INFO) == 32


@pytest.mark.skipif(sys.platform != "win32", reason="nur Windows")
def test_windows_hid_reports(monkeypatch):
    from keyboard_tester.capture.windows import DeviceCapture

    events = []
    capture = DeviceCapture(events.append, lambda: True)
    capture._devices[7] = DeviceInfo(0x1044, 0x7A03)
    capture._keyboards = {"1044:7A03"}
    volume = {(0x0C, 0xE9)}
    monkeypatch.setattr(
        capture, "_usages", lambda _, report: volume if report == b"\x01\xe9" else set())
    for report in (b"\x01\xe9", b"\x01\x00", b"\x04\x02", b"\x04\x02", b"\x04\x00", b"\x04\x02"):
        capture._report(7, report)
    assert [(e.raw, e.code, e.pressed) for e in events] == [
        ("Usage 0C:E9", "AudioVolumeUp", True),
        ("Usage 0C:E9", "AudioVolumeUp", False),
        ("HID 04 02", None, None),
        ("HID 04 02", None, None),
    ]


@pytest.mark.skipif(sys.platform != "win32", reason="nur Windows")
def test_windows_altgr_is_not_counted_as_control():
    import ctypes

    from PySide6.QtWidgets import QApplication, QWidget

    from keyboard_tester.capture.windows import WM_KEYDOWN, WM_SYSKEYDOWN, SystemCapture

    app = QApplication.instance() or QApplication([])
    events = []
    capture = SystemCapture(events.append, lambda: True)
    capture.start()
    window = QWidget()
    handle = int(window.winId())
    post = ctypes.windll.user32.PostMessageW
    post.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]

    def pump():
        for _ in range(5):
            app.processEvents()
            time.sleep(0.005)

    try:
        for _ in range(20):  # beide Nachrichten brauchen denselben Zeitstempel
            events.clear()
            post(handle, WM_KEYDOWN, 0x11, 0x001D0001)
            post(handle, WM_SYSKEYDOWN, 0x12, 0x21380001)
            pump()
            if len(events) == 1:
                break
        assert [e.code for e in events] == ["AltRight"]
        events.clear()
        post(handle, WM_KEYDOWN, 0x11, 0x001D0001)
        pump()
        assert [e.code for e in events] == ["ControlLeft"]
    finally:
        app.removeNativeEventFilter(capture)
        app.removeEventFilter(capture._swallower)
