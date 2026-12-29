# PyInstaller-Bauanleitung: pyinstaller packaging/keyboard-tester.spec
# Ordner statt Einzeldatei: startet schneller, löst seltener Virenscanner aus und
# lässt die Qt-Bibliotheken austauschbar (Bedingung der LGPL).
import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
PACKAGE = ROOT / "src" / "keyboard_tester"
VERSION = re.search(r'__version__ = "(.+?)"', (PACKAGE / "__init__.py").read_text("utf-8"))[1]
ICON = {"win32": "icon.ico", "darwin": "icon.icns"}.get(sys.platform)
ICON = str(ROOT / "packaging" / ICON) if ICON else None

analysis = Analysis(
    [str(PACKAGE / "__main__.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(PACKAGE / "icon.png"), "keyboard_tester"),
        (str(ROOT / "LICENSE"), "."),
        (str(ROOT / "THIRD_PARTY.md"), "."),
    ],
    excludes=["tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick"],
)
# Teile von Qt, die diese Oberfläche nicht braucht (rund 30 MB)
UNUSED = ("opengl32sw", "qdirect2d", "qtuiotouch", "qt6network", "qtnetwork", "translations")
for name in ("binaries", "datas"):
    kept = [e for e in getattr(analysis, name) if not any(u in e[0].lower() for u in UNUSED)]
    setattr(analysis, name, kept)
exe = EXE(
    PYZ(analysis.pure), analysis.scripts, exclude_binaries=True,
    name="KeyboardTester", console=False, icon=ICON, upx=False,
)
bundle = COLLECT(exe, analysis.binaries, analysis.datas, name="KeyboardTester", upx=False)
if sys.platform == "darwin":
    BUNDLE(
        bundle, name="Keyboard Tester.app", icon=ICON, version=VERSION,
        bundle_identifier="de.derbto.keyboard-tester",
        info_plist={"NSHighResolutionCapable": True, "NSPrincipalClass": "NSApplication"},
    )
