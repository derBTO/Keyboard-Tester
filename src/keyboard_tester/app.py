"""Hauptfenster und Programmstart."""

from __future__ import annotations

import argparse
import os
import sys
from collections import deque
from datetime import datetime

from PySide6.QtCore import QEvent, QLocale, QSettings, Qt, QTimer
from PySide6.QtGui import QFontDatabase, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import __version__, capture, layouts
from .capture import DeviceError, KeyEvent
from .i18n import set_language, tr
from .keyboard_view import KeyboardView
from .keycodes import MAC_PC_ALIASES
from .state import TestState

LOG_LINES = 500
PULSE_MS = 150
STYLE = """
QWidget { background: #1d2127; color: #e8eaed; font-size: 13px; }
QComboBox, QPushButton { background: #2b3038; border: 1px solid #3d444f; border-radius: 6px;
    padding: 5px 10px; }
QPushButton:hover, QComboBox:hover { border-color: #6b7482; }
QComboBox QAbstractItemView { background: #2b3038; selection-background-color: #1f8a3b; }
QPlainTextEdit { background: #15181d; border: 1px solid #3d444f; border-radius: 6px; }
QProgressBar { background: #15181d; border: none; border-radius: 4px; max-height: 8px; }
QProgressBar::chunk { background: #35b558; border-radius: 4px; }
QToolTip { background: #2b3038; color: #e8eaed; border: 1px solid #3d444f; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #6b7482; border-radius: 4px;
    background: #15181d; }
QCheckBox::indicator:checked { background: #35b558; border-color: #35b558; }
QScrollBar { background: #15181d; width: 10px; height: 10px; }
QScrollBar::handle { background: #3d444f; border-radius: 5px; min-width: 30px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QLabel#muted { color: #9aa3af; }
QLabel#banner { background: #2b3038; border-radius: 6px; padding: 7px 10px; }
QLabel#banner[warn="true"] { background: #5a4310; color: #ffe2a0; }
QMenu { background: #2b3038; border: 1px solid #6b7482; }
QMenu::item { background: transparent; padding: 6px 16px; }
QMenu::item:selected { background: #1f8a3b; }
"""


def default_legend() -> str:
    territory = QLocale.system().name()
    language, _, country = territory.partition("_")
    if country == "GB":
        return "uk"
    return language if language in ("de", "fr") else "us"


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings):
        super().__init__()
        self.settings = settings
        language = settings.value("language") or (
            "de" if QLocale.system().name().startswith("de") else "en")
        set_language(language)
        self.legend_id = self._saved("legend", layouts.LEGENDS, default_legend())
        self.keyboard_id = self._saved("keyboard", layouts.KEYBOARDS, "full")
        self.state = TestState(layouts.build(self.keyboard_id, self.legend_id))
        self.view = KeyboardView(self.state, layouts.LEGENDS[self.legend_id])
        self.log: deque[str] = deque(maxlen=LOG_LINES)
        self.device = None  # laufende DeviceCapture
        self.last_event: KeyEvent | None = None
        self.system = capture.create_system(self.handle_event, self.accepts_input)

        self._build_ui(language)
        self._retranslate()
        self.refresh()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(min(1280, screen.width() - 40), min(880, screen.height() - 60))

    def _saved(self, name: str, allowed, fallback: str) -> str:
        value = self.settings.value(name)
        return value if value in allowed else fallback

    # --- Aufbau ---

    def _build_ui(self, language: str) -> None:
        self.keyboard_box, self.legend_box = QComboBox(), QComboBox()
        self.language_box, self.device_box = QComboBox(), QComboBox()
        for key in layouts.KEYBOARDS:
            self.keyboard_box.addItem(layouts.build(key, self.legend_id).name, key)
        for legend in layouts.LEGENDS.values():
            self.legend_box.addItem(legend.name, legend.id)
        self.language_box.addItem("Deutsch", "de")
        self.language_box.addItem("English", "en")
        for box, value in (
            (self.keyboard_box, self.keyboard_id),
            (self.legend_box, self.legend_id),
            (self.language_box, language),
        ):
            box.setCurrentIndex(box.findData(value))
        self.device_box.addItem("", None)
        self.device_box.setMinimumWidth(180)
        self.raw_check = QCheckBox()
        self.reset_button, self.copy_button = QPushButton(), QPushButton()
        self.labels = {name: QLabel() for name in ("keyboard", "legend", "language", "device")}

        top = QHBoxLayout()
        for name, box in (("keyboard", self.keyboard_box), ("legend", self.legend_box)):
            top.addWidget(self.labels[name])
            top.addWidget(box)
        top.addSpacing(12)
        top.addWidget(self.raw_check)
        top.addWidget(self.labels["device"])
        top.addWidget(self.device_box)
        top.addStretch()
        top.addWidget(self.labels["language"])
        top.addWidget(self.language_box)

        self.banner = QLabel(objectName="banner", wordWrap=True)
        self.banner.setMinimumHeight(34)
        self.progress = QProgressBar(textVisible=False)
        self.progress_label = QLabel()
        self.missing_label = QLabel(objectName="muted", wordWrap=True)

        mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.last_title = QLabel(objectName="muted")
        self.last_raw = QLabel()
        self.last_raw.setFont(mono)
        self.last_raw.setStyleSheet("font-size: 26px; font-weight: bold;")
        self.last_info = QLabel(wordWrap=True)
        self.held_label = QLabel(objectName="muted", wordWrap=True)
        self.log_title = QLabel(objectName="muted")
        self.log_view = QPlainTextEdit(readOnly=True)
        self.log_view.setFont(mono)
        self.log_view.setMinimumHeight(110)
        self.log_view.setMaximumBlockCount(LOG_LINES)
        self.log_view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        left = QVBoxLayout()
        for widget in (self.last_title, self.last_raw, self.last_info, self.held_label):
            left.addWidget(widget)
        left.addStretch()
        buttons = QHBoxLayout()
        buttons.addWidget(self.reset_button)
        buttons.addWidget(self.copy_button)
        buttons.addStretch()
        left.addLayout(buttons)
        bottom = QGridLayout()
        bottom.addLayout(left, 0, 0, 2, 1)
        bottom.addWidget(self.log_title, 0, 1)
        bottom.addWidget(self.log_view, 1, 1)
        bottom.setColumnStretch(0, 2)
        bottom.setColumnStretch(1, 3)
        bottom.setRowStretch(1, 1)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        layout.addLayout(top)
        layout.addWidget(self.banner)
        layout.addWidget(self.view, 5)
        layout.addWidget(self.progress_label)
        layout.addWidget(self.progress)
        layout.addWidget(self.missing_label)
        layout.addLayout(bottom, 2)
        self.setCentralWidget(page)

        self.keyboard_box.activated.connect(self._layout_chosen)
        self.legend_box.activated.connect(self._layout_chosen)
        self.language_box.activated.connect(self._language_chosen)
        self.device_box.activated.connect(self._device_chosen)
        self.raw_check.clicked.connect(self._raw_clicked)
        self.reset_button.clicked.connect(self.reset)
        self.copy_button.clicked.connect(self._copy_log)
        self.view.clicked.connect(lambda: self._set_teaching(None))
        self.view.menu_requested.connect(self._key_menu)

    def _retranslate(self) -> None:
        self.setWindowTitle(f"Keyboard Tester {__version__}")
        for name, widget in self.labels.items():
            widget.setText(tr(name))
        self.raw_check.setText(tr("raw_mode"))
        self.raw_check.setToolTip(tr("raw_mode_tip"))
        self.reset_button.setText(tr("reset"))
        self.copy_button.setText(tr("copy"))
        self.last_title.setText(tr("last"))
        self.log_title.setText(tr("log"))
        self.device_box.setItemText(0, tr("all_devices"))
        self._say(tr("ready"))
        self._show_last()

    # --- Start ---

    def start(self) -> None:
        self.system.start()
        # Unter Windows braucht Geräte-RAW keine Freigabe und ist deshalb vorgewählt.
        default = "true" if sys.platform == "win32" else "false"
        if self.settings.value("raw", default) == "true":
            self.set_raw(True, quiet=True)

    def accepts_input(self) -> bool:
        return (
            self.isActiveWindow()
            and QApplication.activePopupWidget() is None
            and QApplication.activeModalWidget() is None
        )

    def set_raw(self, enabled: bool, quiet: bool = False) -> None:
        if self.device:
            self.device.stop()
            self.device = None
        self.state.release_all()
        if enabled:
            device = capture.create_device(self.handle_event, self.accepts_input)
            try:
                device.start()
                self.device = device
            except DeviceError as error:
                enabled = False
                if not quiet:
                    hint = tr(f"hint_{error.reason}", detail=str(error))
                    QMessageBox.information(
                        self, tr("raw_failed_title"), tr("raw_failed", hint=hint))
        self.raw_check.setChecked(enabled)
        self._fill_devices()
        self.refresh()

    def _fill_devices(self) -> None:
        self.device_box.clear()
        self.device_box.addItem(tr("all_devices"), None)
        found = self.device.devices() if self.device else []
        for info in found:
            self.device_box.addItem(str(info), info.id)
        self.device_box.setEnabled(bool(found))
        if self.settings.value("keyboard") is None:  # noch nichts gewählt: Modell erkennen
            for info in found:
                model = layouts.KNOWN_DEVICES.get((info.vendor, info.product))
                if model:
                    self.keyboard_box.setCurrentIndex(self.keyboard_box.findData(model))
                    self._apply_layout()
                    break

    # --- Ereignisse ---

    def handle_event(self, event: KeyEvent) -> None:
        wanted = self.device_box.currentData()
        if event.source == "device" and wanted and (
            event.device is None or event.device.id != wanted
        ):
            return
        code = self._resolve(event)
        if not event.repeat:
            self._add_log(event, code)
        # Läuft Geräte-RAW, zählt nur das, was wirklich von der Tastatur kommt.
        # Die Systemcodes stehen dann zum Vergleich im Protokoll.
        if self.device and event.source == "system":
            return
        self.last_event = event
        self._show_last(code)
        if self.view.teaching and event.pressed is not False:
            self._teach(event, code)
            return
        if event.pressed is False:
            self.state.release(code)
        elif not event.repeat:
            self.state.press(code)
            if event.pressed is None:
                QTimer.singleShot(PULSE_MS, lambda: self._end_pulse(code))
        self.refresh()

    def _end_pulse(self, code: str) -> None:
        self.state.release(code)
        self.refresh()

    def _resolve(self, event: KeyEvent) -> str:
        """Ereignis einer Taste auf dem Bildschirm zuordnen."""
        codes = self.state.keyboard.codes
        if event.code in codes:
            return event.code
        alias = MAC_PC_ALIASES.get(event.code) if sys.platform == "darwin" else None
        if alias in codes and event.source == "system":
            return alias
        taught = self.settings.value(self._teach_key(event))
        if taught in codes:
            return taught
        if event.code:
            return event.code
        code = f"Raw:{event.signature}"
        self.view.names[code] = event.raw
        return code

    @staticmethod
    def _teach_key(event: KeyEvent) -> str:
        # QSettings behandelt Schrägstriche als Gruppen, im Rohwert kommen keine vor.
        return f"taught/{event.source}|{event.signature}"

    def _teach(self, event: KeyEvent, code: str) -> None:
        target = self.view.teaching
        if code in self.state.keyboard.codes and code != target:
            self._set_teaching(None)
            self._say(tr("teach_conflict", key=self._name(code)))
        else:
            self.settings.setValue(self._teach_key(event), target)
            self.state.forget(code)
            self.state.press(target)
            self.state.release(target)
            self._set_teaching(None)
            self._say(tr("taught", key=self._name(target)))
        self.refresh()

    def _set_teaching(self, code: str | None) -> None:
        if code is None and self.view.teaching is None:
            return
        self.view.teaching = code
        self._say(tr("teaching", key=self._name(code)) if code else tr("ready"))
        self.view.update()

    def _key_menu(self, code: str, position) -> None:
        menu = QMenu(self)
        special = any(k.code == code and k.special for k in self.state.keyboard.keys)
        teach = menu.addAction(tr("teach")) if special else None
        taught = [k for k in self._taught_keys() if self.settings.value(k) == code]
        unteach = menu.addAction(tr("unteach")) if taught else None
        forget = menu.addAction(tr("forget")) if code in self.state.counts else None
        chosen = None if menu.isEmpty() else menu.exec(position)
        if chosen is None:
            return
        if chosen is teach:
            self._set_teaching(code)
        elif chosen is unteach:
            for key in taught:
                self.settings.remove(key)
        elif chosen is forget:
            self.state.forget(code)
            self.refresh()

    def _taught_keys(self) -> list[str]:
        return [k for k in self.settings.allKeys() if k.startswith("taught/")]

    # --- Anzeige ---

    def _name(self, code: str) -> str:
        return self.view.names.get(code) or layouts.full_label(
            code, self.view.legend, self.state.keyboard)

    def _say(self, text: str) -> None:
        self.message = text
        self.banner.setText(text)

    def _direction(self, event: KeyEvent) -> str:
        return tr("pulse" if event.pressed is None else "down" if event.pressed else "up")

    def _show_last(self, code: str | None = None) -> None:
        event = self.last_event
        if event is None:
            self.last_raw.setText("–")
            self.last_info.setText(tr("none"))
            return
        code = code or self._resolve(event)
        self.last_raw.setText(event.raw)
        name = tr("unknown") if code.startswith("Raw:") else f"{self._name(code)} ({code})"
        lines = [f"{name}, {self._direction(event)}", event.details]
        lines.append(str(event.device) if event.device else tr(f"source_{event.source}"))
        self.last_info.setText("\n".join(line for line in lines if line))

    def _add_log(self, event: KeyEvent, code: str) -> None:
        name = tr("unknown") if code.startswith("Raw:") else self._name(code)
        line = "  ".join((
            datetime.now().strftime("%H:%M:%S.%f")[:-3],
            f"{tr('source_' + event.source):<6}",
            f"{self._direction(event):<11}",
            f"{event.raw:<12}",
            f"{name:<14}",
            event.details,
            f"[{event.device.id}]" if event.device else "",
        )).rstrip()
        self.log.append(line)
        self.log_view.appendPlainText(line)
        bar = self.log_view.verticalScrollBar()
        bar.setValue(bar.maximum())

    def refresh(self) -> None:
        state = self.state
        self.progress.setMaximum(state.total)
        self.progress.setValue(state.done)
        self.progress_label.setText(tr("progress", done=state.done, total=state.total))
        missing = state.missing
        if missing:
            names = ", ".join(self._name(c) for c in missing[:20])
            if len(missing) > 20:
                names += " " + tr("more", n=len(missing) - 20)
            self.missing_label.setText(tr("missing", keys=names))
        else:
            self.missing_label.setText(tr("complete"))
        held = ", ".join(self._name(c) for c in state.held)
        self.held_label.setText(tr("held", keys=held) if held else tr("held_none"))
        self.view.update()

    # --- Bedienung ---

    def _layout_chosen(self) -> None:
        self._apply_layout()
        self.settings.setValue("keyboard", self.keyboard_id)
        self.settings.setValue("legend", self.legend_id)

    def _apply_layout(self) -> None:
        self.keyboard_id = self.keyboard_box.currentData()
        self.legend_id = self.legend_box.currentData()
        self._set_teaching(None)
        self.state.set_keyboard(layouts.build(self.keyboard_id, self.legend_id))
        self.view.legend = layouts.LEGENDS[self.legend_id]
        self.refresh()

    def _language_chosen(self) -> None:
        language = self.language_box.currentData()
        self.settings.setValue("language", language)
        set_language(language)
        self.view.teaching = None
        self._retranslate()
        self.refresh()

    def _device_chosen(self) -> None:
        self.state.release_all()
        self.refresh()

    def _raw_clicked(self, enabled: bool) -> None:
        self.set_raw(enabled)
        self.settings.setValue("raw", "true" if self.device else "false")

    def _copy_log(self) -> None:
        QGuiApplication.clipboard().setText("\n".join(self.log))
        self._say(tr("copied"))

    def reset(self) -> None:
        self._set_teaching(None)
        self.state.reset()
        self.log.clear()
        self.log_view.clear()
        self.last_event = None
        self._say(tr("ready"))
        self._show_last()
        self.refresh()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange and hasattr(self, "banner"):
            active = self.isActiveWindow()
            self.banner.setText(self.message if active else tr("inactive"))
            self.banner.setProperty("warn", not active)
            self.banner.style().polish(self.banner)
            if not active:  # Loslassen kommt ohne Fokus nicht mehr an
                self.state.release_all()
                self.refresh()

    def closeEvent(self, event):
        if self.device:
            self.device.stop()
            self.device = None
        super().closeEvent(event)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="keyboard-tester")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "--selftest", action="store_true",
        help="Fenster kurz öffnen, Eingabemodule starten und beenden (für automatische Tests)")
    options = parser.parse_args(argv)
    if sys.platform.startswith("linux"):
        # Eingabemethoden würden tote Tasten wie ^ und ´ abfangen.
        os.environ["QT_IM_MODULE"] = "none"
        os.environ.pop("QT_IM_MODULES", None)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Keyboard Tester")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    icon = os.path.join(os.path.dirname(__file__), "icon.png")
    app.setWindowIcon(QIcon(icon))
    window = MainWindow(QSettings(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, "KeyboardTester", "settings"))
    window.show()
    window.start()
    window.setFocus(Qt.FocusReason.OtherFocusReason)
    if options.selftest:
        window.set_raw(True, quiet=True)
        QTimer.singleShot(1000, app.quit)
    return app.exec()
