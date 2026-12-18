"""Sorting strategies for directory listings."""
from __future__ import annotations

from .listing import (
    Entry,
    KIND_BLOCK,
    KIND_CHAR,
    KIND_DIR,
    KIND_FIFO,
    KIND_FILE,
    KIND_LINK,
    KIND_SOCKET,
)

SORT_NAME = "name"
SORT_SIZE = "size"
SORT_MTIME = "mtime"
SORT_EXT = "ext"
SORT_TYPE = "type"

SORT_MODES = (SORT_NAME, SORT_SIZE, SORT_MTIME, SORT_EXT, SORT_TYPE)

#: Order used by SORT_TYPE — the documented "least to most file-like" kinds.
_KIND_ORDER = {
    KIND_DIR: 0,
    KIND_FILE: 1,
    KIND_LINK: 2,
    KIND_BLOCK: 3,
    KIND_CHAR: 4,
    KIND_FIFO: 5,
    KIND_SOCKET: 6,
}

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
        kind_rank = _KIND_ORDER.get(entry.kind, len(_KIND_ORDER))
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
