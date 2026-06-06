"""Marked entry selection for multi-file operations."""
from __future__ import annotations

from pathlib import Path


class Selection:
    """A set of marked entries (by absolute path string).

    Selections survive directory reloads because keys are paths,
    and operations (copy/move/delete/archive) act on the whole set.
    """

    def __init__(self) -> None:
        self._paths: set[str] = set()

    def toggle(self, path: Path) -> bool:
        """Toggle a path; returns True when it ended up marked."""
        key = str(path)
        if key in self._paths:
            self._paths.discard(key)
            return False
        self._paths.add(key)
        return True

    def add(self, path: Path) -> None:
        self._paths.add(str(path))

    def remove(self, path: Path) -> None:
        self._paths.discard(str(path))

    def clear(self) -> None:
        self._paths.clear()

    def contains(self, path: Path) -> bool:
        return str(path) in self._paths

    def paths(self) -> list[Path]:
        return sorted((Path(p) for p in self._paths), key=str)

    @property
    def count(self) -> int:
        return len(self._paths)

    def select_range(self, items: list[Path]) -> None:
        """Mark a contiguous range of paths (used by shift+arrow)."""
        for p in items:
            self._paths.add(str(p))
