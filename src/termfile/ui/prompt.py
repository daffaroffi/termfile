"""Prompt input state machine (pure logic).

The TUI feeds key presses into a :class:`Prompt` and reads back the
buffer and cursor offset; unit tests exercise editing behavior without a
terminal.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Prompt:
    """A single-line text editor for command/filter/rename input."""

    mode: str = "command"
    initial: str = ""
    buffer: str = field(default="")
    cursor: int = field(default=0)
    history: list[str] = field(default_factory=list)
    history_index: int | None = None

    def __post_init__(self):
        self.buffer = self.initial
        self.cursor = len(self.initial)

    def reset(self, initial: str = "", mode: str | None = None) -> None:
        if mode:
            self.mode = mode
        self.buffer = initial
        self.cursor = len(initial)
        self.history_index = None

    def insert_char(self, char: str) -> None:
        self.buffer = self.buffer[: self.cursor] + char + self.buffer[self.cursor :]
        self.cursor += 1
        self.history_index = None

    def insert_text(self, text: str) -> None:
        for char in text:
            self.insert_char(char)

    def delete_before(self) -> bool:
        """Delete the char before the cursor; True when something changed."""
        if self.cursor == 0:
            return False
        self.buffer = self.buffer[: self.cursor - 1] + self.buffer[self.cursor :]
        self.cursor -= 1
        return True

    def delete_after(self) -> bool:
        if self.cursor >= len(self.buffer):
            return False
        self.buffer = self.buffer[: self.cursor] + self.buffer[self.cursor + 1 :]
        return True

    def move_left(self) -> None:
        self.cursor = max(0, self.cursor - 1)

    def move_right(self) -> None:
        self.cursor = min(len(self.buffer), self.cursor + 1)

    def move_home(self) -> None:
        self.cursor = 0

    def move_end(self) -> None:
        self.cursor = len(self.buffer)

    def clear(self) -> None:
        self.buffer = ""
        self.cursor = 0

    def commit(self) -> str | None:
        """Push the buffer into history; return it (None when empty)."""
        value = self.buffer
        if value.strip():
            self.history.append(value)
            self.history_index = None
            return value
        return None

    def history_back(self) -> None:
        if not self.history:
            return
        if self.history_index is None:
            self.history_index = len(self.history) - 1
        elif self.history_index > 0:
            self.history_index -= 1
        self.buffer = self.history[self.history_index]
        self.cursor = len(self.buffer)

    def history_forward(self) -> None:
        if self.history_index is None:
            return
        self.history_index += 1
        if self.history_index >= len(self.history):
            self.history_index = None
            self.buffer = ""
            self.cursor = 0
            return
        self.buffer = self.history[self.history_index]
        self.cursor = len(self.buffer)
