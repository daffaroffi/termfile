"""Bookmarked directories, persisted as a plain JSON file."""
from __future__ import annotations

import json
import os
from pathlib import Path

from ..core.errors import ConfigError


def bookmarks_path() -> Path:
    base = os.environ.get("XDG_DATA_HOME")
    root = Path(base) / "termfile" if base else Path.home() / ".local" / "share" / "termfile"
    return root / "bookmarks.json"


class Bookmarks:
    """Ordered collection of bookmarked directory paths."""

    def __init__(self, path: Path | None = None):
        self.path = path or bookmarks_path()
        self._items: list[str] = []

    def load(self) -> "Bookmarks":
        if not self.path.exists():
            return self
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._items = [str(p) for p in data if isinstance(p, str)]
        except (OSError, ValueError) as exc:
            raise ConfigError(f"cannot load bookmarks: {exc}") from exc
        return self

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps(self._items, indent=2), encoding="utf-8"
            )
        except OSError as exc:
            raise ConfigError(f"cannot save bookmarks: {exc}") from exc

    def add(self, directory: str | os.PathLike) -> bool:
        """Add a directory; returns False when already present."""
        value = str(Path(directory))
        if value in self._items:
            return False
        self._items.append(value)
        self.save()
        return True

    def remove(self, directory: str | os.PathLike) -> bool:
        value = str(Path(directory))
        if value not in self._items:
            return False
        self._items.remove(value)
        self.save()
        return True

    def list(self) -> list[str]:
        return list(self._items)

    def contains(self, directory: str | os.PathLike) -> bool:
        return str(Path(directory)) in self._items
