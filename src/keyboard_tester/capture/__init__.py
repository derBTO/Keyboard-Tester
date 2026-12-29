"""Read keyboard input.

SystemCapture  Key codes as the system passes them to programs. No special rights.
DeviceCapture  Raw data straight from the device. One implementation per system.
"""

from __future__ import annotations

import sys

from .base import DeviceError, DeviceInfo, KeyEvent

__all__ = ["DeviceError", "DeviceInfo", "KeyEvent", "create_device", "create_system"]


def create_system(emit, is_active):
    if sys.platform == "win32":
        from .windows import SystemCapture
    elif sys.platform == "darwin":
        from .macos import SystemCapture
    else:
        from .linux import SystemCapture
    return SystemCapture(emit, is_active)


def create_device(emit, is_active):
    if sys.platform == "win32":
        from .windows import DeviceCapture
    elif sys.platform == "darwin":
        from .macos import DeviceCapture
    else:
        from .linux import DeviceCapture
    return DeviceCapture(emit, is_active)
