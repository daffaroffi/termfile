"""Undo journal: record file operations and reverse them.

Only reversible operations are journaled: create, delete, move, rename.
Permanent deletes without trash are NOT recorded (they cannot be undone
reliably), which is why the app defaults to trash.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from .copy import copy_path
from .delete import delete_path
from .move import move_path

log = logging.getLogger("termfile.journal")

KIND_CREATE = "create"
KIND_MKDIR = "mkdir"
KIND_DELETE = "delete"
KIND_MOVE = "move"
KIND_RENAME = "rename"
KIND_COPY = "copy"


@dataclass
class JournalEntry:
    """One reversible operation."""

    kind: str
    path: Path
    extra: Path | None = None  # e.g. destination for move/copy

    def describe(self) -> str:
        if self.kind == KIND_MOVE:
            return f"move {self.path.name} -> {self.extra.name}"
        if self.kind == KIND_COPY:
            return f"copy {self.path.name}"
        if self.kind == KIND_DELETE:
            return f"delete {self.path.name}"
        return f"{self.kind} {self.path.name}"


class Journal:
    """A bounded, undoable operation log."""

    def __init__(self, max_entries: int = 200):
        self._entries: list[JournalEntry] = []
        self.max_entries = max_entries

    def record(self, entry: JournalEntry) -> None:
        self._entries.append(entry)
        if len(self._entries) > self.max_entries:
            self._entries.pop(0)

    def record_many(self, entries: list[JournalEntry]) -> None:
        for entry in entries:
            self.record(entry)

    def can_undo(self) -> bool:
        return bool(self._entries)

    def peek(self) -> JournalEntry | None:
        return self._entries[-1] if self._entries else None

    def clear(self) -> None:
        self._entries.clear()

    def undo_last(self) -> JournalEntry | None:
        """Reverse the most recent operation; returns it (or None)."""
        if not self._entries:
            return None
        entry = self._entries.pop()
        try:
            self._reverse(entry)
        except OSError as exc:
            log.warning("undo failed for %s: %s", entry.describe(), exc)
        return entry

    def _reverse(self, entry: JournalEntry) -> None:
        if entry.kind in (KIND_CREATE, KIND_MKDIR, KIND_COPY):
            delete_path(entry.path)
        elif entry.kind == KIND_DELETE:
            # restore from trash is not guaranteed; just log the note
            log.info("cannot auto-restore delete of %s", entry.path)
        elif entry.kind in (KIND_MOVE, KIND_RENAME):
            if entry.extra is not None and entry.extra.exists():
                move_path(entry.extra, entry.path)
