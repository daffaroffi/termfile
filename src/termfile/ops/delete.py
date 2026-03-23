"""Delete files and directories (permanent removal)."""
from __future__ import annotations

import shutil
from pathlib import Path

from ..core.errors import SourceNotFound


def delete_path(path: Path) -> int:
    """Permanently delete *path*.

    Returns the number of files removed (1 for a file, more for a tree).
    """
    path = Path(path)
    if path.is_symlink() or path.is_file():
        if not path.exists() and not path.is_symlink():
            raise SourceNotFound(f"no such file: {path}")
        path.unlink()
        return 1
    if path.is_dir():
        if not path.exists():
            raise SourceNotFound(f"no such directory: {path}")
        count = _count_entries(path) + 1
        shutil.rmtree(path)
        return count
    raise SourceNotFound(f"no such path: {path}")


def delete_many(paths: list[Path]) -> int:
    """Delete several paths; total removed entry count."""
    return sum(delete_path(p) for p in paths)


def _count_entries(path: Path) -> int:
    total = 0
    for _root, dirs, files in __import__("os").walk(path):
        total += len(files) + len(dirs)
    return total
