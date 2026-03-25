"""Rename a single entry."""
from __future__ import annotations

import os
from pathlib import Path

from ..core.errors import DestinationExists, SourceNotFound
from ..core.paths import sibling, unique_name


def rename_path(path: Path, new_name: str, auto_rename: bool = False) -> Path:
    """Rename *path* to *new_name* inside the same directory.

    Empty or dot-only names are rejected. When the target exists and
    *auto_rename* is set, a unique suffix is appended instead of failing.
    """
    if not new_name.strip() or new_name in (".", ".."):
        raise ValueError("invalid name")

    path = Path(path)
    if not path.exists() and not path.is_symlink():
        raise SourceNotFound(f"no such file: {path}")

    dst = sibling(path, new_name)
    if dst.exists() and not auto_rename:
        raise DestinationExists(f"{dst} already exists")
    if dst.exists() and auto_rename:
        dst = unique_name(dst)

    os.rename(path, dst)
    return dst


def rename_many(paths: list[Path], template: str) -> list[Path]:
    """Rename several files using a template with an index placeholder.

    Template example: ``backup-{n}.tar.gz`` where ``{n}`` is replaced by
    a zero-padded index.
    """
    results: list[Path] = []
    for index, path in enumerate(paths, start=1):
        name = template.format(n=f"{index:02d}")
        results.append(rename_path(path, name, auto_rename=True))
    return results
