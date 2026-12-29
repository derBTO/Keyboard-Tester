"""Testzustand ohne Oberfläche: was wurde gedrückt, was fehlt noch."""

from __future__ import annotations

from .layouts import Keyboard


class TestState:
    __test__ = False  # kein pytest-Test

    def __init__(self, keyboard: Keyboard):
        self.keyboard = keyboard
        self.counts: dict[str, int] = {}
        self.held: dict[str, None] = {}  # geordnete Menge
        self.extras: list[str] = []

    def set_keyboard(self, keyboard: Keyboard) -> None:
        """Modell wechseln, Ergebnisse behalten."""
        self.keyboard = keyboard
        codes = keyboard.codes
        self.extras = [c for c in self.counts if c not in codes]

    def press(self, code: str) -> None:
        if code in self.held:
            return
        self.held[code] = None
        self.counts[code] = self.counts.get(code, 0) + 1
        if code not in self.keyboard.codes and code not in self.extras:
            self.extras.append(code)

    def release(self, code: str) -> None:
        self.held.pop(code, None)

    def release_all(self) -> None:
        self.held.clear()

    def forget(self, code: str) -> None:
        self.counts.pop(code, None)
        self.held.pop(code, None)
        if code in self.extras:
            self.extras.remove(code)

    def reset(self) -> None:
        self.counts.clear()
        self.held.clear()
        self.extras.clear()

    def _regular(self) -> list[str]:
        return [k.code for k in self.keyboard.keys if not k.special]

    @property
    def total(self) -> int:
        return len(self._regular())

    @property
    def done(self) -> int:
        return sum(c in self.counts for c in self._regular())

    @property
    def missing(self) -> list[str]:
        return [c for c in self._regular() if c not in self.counts]
