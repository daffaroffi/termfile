"""Symlink inspection and creation helpers."""
from __future__ import annotations

import os
from pathlib import Path

from .errors import PathError


def is_symlink(path: Path) -> bool:
    try:
        return os.path.islink(path)
    except OSError:
        return False


def is_broken(path: Path) -> bool:
    """True when *path* is a symlink whose target does not exist."""
    if not is_symlink(path):
        return False
    try:
        return not path.exists()
    except OSError:
        return True


def read_target(path: Path) -> str:
    """Return the raw target string of a symlink."""
    try:
        return os.readlink(path)
    except OSError as exc:
        raise PathError(f"cannot read link {path}: {exc}") from exc


def resolve(path: Path) -> Path:
    """Resolve a symlink to its final target (strict)."""
    try:
        return path.resolve()
    except OSError as exc:
        raise PathError(f"cannot resolve {path}: {exc}") from exc


def create_link(target: str, link_path: Path, symbolic: bool = True) -> Path:
    """Create a symlink (or hard link) at *link_path*."""
    link_path = Path(link_path)
    if link_path.exists():
        raise PathError(f"{link_path}: already exists")
    try:
        if symbolic:
            os.symlink(target, link_path)
        else:
            os.link(target, link_path)
    except OSError as exc:
        raise PathError(f"cannot create link: {exc}") from exc
    return link_path


def link_chain(path: Path, limit: int = 40) -> list[Path]:
    """Follow a chain of symlinks up to *limit*, returning each hop."""
    hops: list[Path] = []
    current = path
    for _ in range(limit):
        if not is_symlink(current):
            break
        hops.append(current)
        current = (current.parent / read_target(current))
    return hops
