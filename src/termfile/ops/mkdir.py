"""Create directories and empty files."""
from __future__ import annotations

from pathlib import Path


def mkdir_path(path: Path, parents: bool = True) -> Path:
    """Create a directory (recursively by default). Returns it."""
    path = Path(path)
    path.mkdir(parents=parents, exist_ok=True)
    return path


def touch_path(path: Path) -> Path:
    """Create an empty file (or update its mtime). Returns it."""
    path = Path(path)
    path.touch(exist_ok=True)
    return path


def mkdir_nested(base: Path, relative: str) -> Path:
    """Create *relative* (possibly nested) inside *base* safely."""
    base = Path(base)
    target = base.joinpath(*[part for part in relative.split("/") if part])
    target.mkdir(parents=True, exist_ok=True)
    return target
