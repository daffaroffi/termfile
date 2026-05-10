"""Hard link creation and management."""
from __future__ import annotations

import os
from pathlib import Path

from ..core.errors import OpError


def hardlink_path(src: Path, dst: Path, overwrite: bool = False) -> Path:
    """Create a hard link at *dst* pointing to *src*."""
    src = Path(src)
    dst = Path(dst)
    if not src.exists():
        raise OpError(f"no such file: {src}")
    if dst.exists() and not overwrite:
        raise OpError(f"{dst} already exists")
    try:
        os.link(src, dst)
    except OSError as exc:
        raise OpError(f"cannot create hard link: {exc}") from exc
    return dst


def link_count(path: Path) -> int | None:
    """Return the number of hard links to *path* (nlink)."""
    try:
        return path.stat().st_nlink
    except OSError:
        return None
