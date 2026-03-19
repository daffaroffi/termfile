"""Sorting strategies for directory listings."""
from __future__ import annotations

from .listing import Entry, KIND_DIR

SORT_NAME = "name"
SORT_SIZE = "size"
SORT_MTIME = "mtime"
SORT_EXT = "ext"
SORT_TYPE = "type"

SORT_MODES = (SORT_NAME, SORT_SIZE, SORT_MTIME, SORT_EXT, SORT_TYPE)

#: Directories always sort before files regardless of the chosen key.
_DIR_FIRST = True


def _key(entry: Entry, mode: str):
    if mode == SORT_SIZE:
        return (not entry.is_dir, -entry.sortable_size)
    if mode == SORT_MTIME:
        return (not entry.is_dir, -entry.mtime)
    if mode == SORT_EXT:
        return (not entry.is_dir, entry.extension, entry.name.lower())
    if mode == SORT_TYPE:
        kind_rank = 0 if entry.kind == KIND_DIR else 1
        return (kind_rank, entry.name.lower())
    return (not entry.is_dir, entry.name.lower())


def sort_entries(entries: list[Entry], mode: str = SORT_NAME) -> list[Entry]:
    """Return a new list of entries ordered by *mode*."""
    if mode not in SORT_MODES:
        mode = SORT_NAME
    ordered = sorted(entries, key=lambda e: _key(e, mode))
    if not _DIR_FIRST:
        return ordered
    return ordered
