"""Confirmation dialog: pure logic for y/n answers.

The TUI renders a prompt and feeds single-char responses here; tests
exercise the decision logic without a terminal.
"""
from __future__ import annotations

from dataclasses import dataclass, field

YES_KEYS = ("y", "Y", "yes", "ya")
NO_KEYS = ("n", "N", "no", "tidak")


@dataclass
class ConfirmDialog:
    """Stateful yes/no dialog."""

    question: str = ""
    default: bool = False
    _answered: bool = field(default=False)
    _result: bool = field(default=False)

    def reset(self, question: str, default: bool = False) -> None:
        self.question = question
        self.default = default
        self._answered = False
        self._result = default

    def feed(self, key: str) -> bool | None:
        """Process a key; returns the answer once decided (None otherwise)."""
        key = key.strip()
        if key.lower() in YES_KEYS:
            self._answered = True
            self._result = True
            return True
        if key.lower() in NO_KEYS:
            self._answered = True
            self._result = False
            return False
        if key in ("enter", "\n", "\r"):
            self._answered = True
            return self._result if self._answered else self.default
        if key in ("escape", "cancel"):
            self._answered = True
            self._result = False
            return False
        return None

    @property
    def answered(self) -> bool:
        return self._answered

    def render(self) -> str:
        hint = "[Y/n]" if self.default else "[y/N]"
        return f"{self.question} {hint}"
