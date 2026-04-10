"""In-memory navigation history with back/forward stacks."""
from __future__ import annotations

from pathlib import Path


class NavHistory:
    """Tracks visited directories so back/forward work like a browser."""

    def __init__(self, start: str | Path | None = None):
        self._back: list[str] = []
        self._forward: list[str] = []
        if start is not None:
            self._back.append(str(start))

    def current(self) -> str | None:
        return self._back[-1] if self._back else None

    def visit(self, directory: str | Path) -> None:
        """Record a new current directory, clearing the forward stack."""
        value = str(directory)
        if self._back and self._back[-1] == value:
            return
        self._back.append(value)
        self._forward.clear()

    def back(self) -> str | None:
        """Move back one step; returns the new current dir or None."""
        if len(self._back) <= 1:
            return None
        moved = self._back.pop()
        self._forward.append(moved)
        return self.current()

    def forward(self) -> str | None:
        if not self._forward:
            return None
        moved = self._forward.pop()
        self._back.append(moved)
        return moved

    def can_go_back(self) -> bool:
        return len(self._back) > 1

    def can_go_forward(self) -> bool:
        return bool(self._forward)

    def clear(self) -> None:
        self._back.clear()
        self._forward.clear()
