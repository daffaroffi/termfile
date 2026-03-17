"""Directory listing: read a directory into typed Entry objects."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from .errors import PermissionDenied

#: Entry kinds, ordered from least to most "file-like" so sorting is stable.
KIND_DIR = "dir"
KIND_FILE = "file"
KIND_LINK = "link"
KIND_BLOCK = "block"
KIND_CHAR = "char"
KIND_FIFO = "fifo"
KIND_SOCKET = "socket"


def classify(path: Path, is_dir: bool, is_link: bool) -> str:
    """Map a path's stat info to a kind string."""
    if is_link:
        return KIND_LINK
    if is_dir:
        return KIND_DIR
    try:
        st = path.stat()
    except OSError:
        return KIND_FILE
    import stat as stat_module

    if stat_module.S_ISBLK(st.st_mode):
        return KIND_BLOCK
    if stat_module.S_ISCHR(st.st_mode):
        return KIND_CHAR
    if stat_module.S_ISFIFO(st.st_mode):
        return KIND_FIFO
    if stat_module.S_ISSOCK(st.st_mode):
        return KIND_SOCKET
    return KIND_FILE


@dataclass(frozen=True)
class Entry:
    """One item in a directory listing."""

    name: str
    path: Path
    kind: str
    size: int
    mtime: float
    is_dir: bool
    is_link: bool
    is_broken_link: bool = False

    @property
    def extension(self) -> str:
        if self.path is None:
            return ""
        return self.path.suffix.lstrip(".").lower()

    @property
    def sortable_size(self) -> int:
        """Directories sort by size 0 when a size-first sort is requested."""
        return self.size if not self.is_dir else 0


def _entry_for(path: Path) -> Entry:
    """Build an Entry for *path*, tolerating broken symlinks."""
    try:
        st = path.lstat()
    except OSError:
        return Entry(path.name, path, KIND_FILE, 0, 0.0, False, False)
    is_link = os.path.islink(path)
    is_dir = not is_link and os.path.isdir(path)
    kind = classify(path, is_dir, is_link)
    is_broken = False
    if is_link:
        try:
            target = path.resolve()
            is_broken = not target.exists() and not os.path.islink(target)
        except OSError:
            is_broken = True
    return Entry(
        name=path.name,
        path=path,
        kind=kind,
        size=st.st_size,
        mtime=st.st_mtime,
        is_dir=is_dir,
        is_link=is_link,
        is_broken_link=is_broken,
    )


def list_dir(directory: str | os.PathLike) -> list[Entry]:
    """List *directory*, returning Entry objects.

    Raises :class:`PermissionDenied` when the directory cannot be read.
    """
    path = Path(directory)
    try:
        names = sorted(os.listdir(path))
    except PermissionError as exc:
        raise PermissionDenied(f"permission denied: {path}") from exc
    except FileNotFoundError as exc:
        raise PermissionDenied(f"no such directory: {path}") from exc

    entries: list[Entry] = []
    for name in names:
        try:
            entries.append(_entry_for(path / name))
        except OSError:
            # A single unreadable entry should not break the whole listing.
            continue
    return entries


def walk(directory: str | os.PathLike, follow_links: bool = False) -> Iterator[Path]:
    """Yield every path under *directory* (depth-first)."""
    for root, dirs, files in os.walk(directory, followlinks=follow_links):
        for name in files:
            yield Path(root) / name
        for name in dirs:
            yield Path(root) / name
