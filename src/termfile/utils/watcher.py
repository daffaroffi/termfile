"""Lightweight polling directory watcher.

Watches a directory tree without external dependencies. Every poll cycle
the snapshot is compared against the previous one and added, removed and
changed paths are reported to a callback. Designed for servers where
``inotify`` may be unavailable or too coarse.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import TermfileError

#: event kinds emitted by :class:`Watcher`
CREATED = "created"
MODIFIED = "modified"
REMOVED = "removed"


@dataclass
class FileEvent:
    """A single change detected between two snapshots."""

    kind: str  # one of CREATED / MODIFIED / REMOVED
    path: Path

    def render(self) -> str:
        return f"{self.kind}: {self.path}"


@dataclass
class Watcher:
    """Poll a directory tree and emit change events."""

    root: Path
    interval: float = 1.0
    ignore_hidden: bool = True
    on_event: callable = lambda event: None  # type: ignore[assignment]
    _snapshot: dict[str, tuple[int, float]] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        self.root = Path(self.root)
        if not self.root.is_dir():
            raise TermfileError(f"watcher root is not a directory: {self.root}")

    def _key(self, path: Path) -> str:
        rel = path.relative_to(self.root).as_posix()
        return rel

    def _scan(self) -> dict[str, tuple[int, float]]:
        snapshot: dict[str, tuple[int, float]] = {}
        for base, dirs, files in os.walk(self.root):
            base_path = Path(base)
            if self.ignore_hidden:
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                files = [f for f in files if not f.startswith(".")]
            for name in files + dirs:
                path = base_path / name
                try:
                    st = path.stat()
                except OSError:
                    continue
                snapshot[self._key(path)] = (st.st_size, st.st_mtime)
        return snapshot

    def poll(self) -> list[FileEvent]:
        """Compare the current tree with the last snapshot.

        The first poll records a baseline and returns an empty list.
        """
        current = self._scan()
        if not self._snapshot:
            self._snapshot = current
            return []
        events: list[FileEvent] = []
        for key, info in current.items():
            if key not in self._snapshot:
                events.append(FileEvent(CREATED, self.root / key))
            elif self._snapshot[key] != info:
                events.append(FileEvent(MODIFIED, self.root / key))
        for key in self._snapshot:
            if key not in current:
                events.append(FileEvent(REMOVED, self.root / key))
        self._snapshot = current
        for event in events:
            self.on_event(event)
        return events

    def run(self, iterations: int | None = None) -> None:
        """Block in a poll loop, dispatching events to the callback.

        With ``iterations`` set, stops after that many polls (useful for
        tests and cron-style invocations).
        """
        count = 0
        while iterations is None or count < iterations:
            self.poll()
            count += 1
            time.sleep(self.interval)
