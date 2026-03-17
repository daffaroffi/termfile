"""Path helpers shared across termfile.

All functions are pure (no I/O) and operate on strings/pathlib objects,
which keeps them trivially unit-testable.
"""
from __future__ import annotations

import os
from pathlib import Path


def expand(path: str | os.PathLike) -> Path:
    """Expand user (~) and environment variables, then absolutize."""
    return Path(os.path.abspath(os.path.expandvars(os.path.expanduser(str(path)))))


def parent_of(path: str | os.PathLike) -> Path:
    """Return the parent directory of *path*."""
    return expand(path).parent


def basename_of(path: str | os.PathLike) -> str:
    """Return the final path component."""
    return expand(path).name


def sibling(path: str | os.PathLike, name: str) -> Path:
    """Return a path next to *path* with the given *name*."""
    return parent_of(path) / name


def is_relative_to(path: Path, base: Path) -> bool:
    """True when *path* is *base* itself or lives inside it."""
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def ensure_not_child(src: Path, dst: Path) -> None:
    """Raise ValueError when *dst* is inside *src* (dangerous moves)."""
    if is_relative_to(dst, src):
        raise ValueError(f"cannot move/copy {src} into itself ({dst})")


def unique_name(path: Path) -> Path:
    """Return *path* with a numeric suffix so it does not collide.

    ``file.txt`` -> ``file (1).txt`` -> ``file (2).txt`` ...
    """
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def same_file(a: Path, b: Path) -> bool:
    """Compare two paths by inode where possible, string otherwise."""
    try:
        return a.stat().st_ino == b.stat().st_ino and a.stat().st_dev == b.stat().st_dev
    except OSError:
        return a == b


def human_relative(path: Path, base: Path) -> str:
    """Render *path* relative to *base* for display ('.' when identical)."""
    try:
        rel = path.relative_to(base)
        return "." if str(rel) == "." else rel.as_posix()
    except ValueError:
        return path.as_posix()


def split_leading(path: Path) -> list[str]:
    """Split a path into its components (e.g. ``/a/b`` -> ``['/', 'a', 'b']``)."""
    parts: list[str] = []
    current = path
    while current != current.parent:
        parts.append(current.name)
        current = current.parent
    parts.append(str(current))  # root or drive
    return list(reversed(parts))
