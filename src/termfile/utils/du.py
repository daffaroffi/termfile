"""Disk usage calculation for files and directories."""
from __future__ import annotations

import os
from pathlib import Path


def du_path(path: Path) -> int:
    """Return the total size in bytes of *path* (recursive for dirs).

    Broken symlinks are skipped; permission errors are ignored for the
    purposes of a best-effort size estimate.
    """
    path = Path(path)
    if path.is_file() or path.is_symlink():
        try:
            return path.lstat().st_size
        except OSError:
            return 0
    total = 0
    try:
        for current, _dirs, files in os.walk(path):
            for name in files:
                try:
                    total += (Path(current) / name).lstat().st_size
                except OSError:
                    continue
    except OSError:
        pass
    return total


def du_many(paths: list[Path]) -> dict[str, int]:
    """Return {path: bytes} for each input path."""
    return {str(p): du_path(p) for p in paths}


def du_per_directory(root: Path, top: int = 10) -> list[tuple[str, int]]:
    """Return the *top* largest direct children of *root* by size."""
    root = Path(root)
    sizes: list[tuple[str, int]] = []
    try:
        for child in sorted(root.iterdir()):
            sizes.append((child.name, du_path(child)))
    except OSError:
        return []
    sizes.sort(key=lambda item: item[1], reverse=True)
    return sizes[:top]
