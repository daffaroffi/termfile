"""Safe delete: move items into the freedesktop Trash.

Uses ``$XDG_DATA_HOME/Trash`` (default ``~/.local/share/Trash``), the
same layout desktop environments use, so trashed items appear in the
GNOME/KDE trash too. Falls back to a ``.trash`` folder in the home
directory when the XDG location is not writable.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from ..core.errors import OpError
from .move import move_path

TRASH_INFO_VERSION = "1"


def trash_dir() -> Path:
    """Resolve the trash root directory, creating it on first use."""
    base = os.environ.get("XDG_DATA_HOME")
    root = Path(base) / "Trash" if base else Path.home() / ".local" / "share" / "Trash"
    if not _writable(root):
        root = Path.home() / ".trash"
    return root


def _writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".tf-probe"
        probe.write_text("x")
        probe.unlink()
        return True
    except OSError:
        return False


def trash_path(path: Path) -> Path:
    """Move *path* into the trash; return its new location."""
    path = Path(path)
    root = trash_dir()
    files_dir = root / "files"
    info_dir = root / "info"
    files_dir.mkdir(parents=True, exist_ok=True)
    info_dir.mkdir(parents=True, exist_ok=True)

    base = path.name
    stem = path.stem
    suffix_ext = path.suffix
    candidate = files_dir / base
    counter = 1
    while candidate.exists():
        candidate = files_dir / f"{stem} ({counter}){suffix_ext}"
        counter += 1

    try:
        move_path(path, candidate)
    except Exception as exc:
        raise OpError(f"cannot move to trash: {exc}") from exc

    info = info_dir / f"{candidate.name}.trashinfo"
    info.write_text(
        "[Trash Info]\n"
        f"Path={os.path.abspath(path)}\n"
        f"DeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n",
        encoding="utf-8",
    )
    return candidate


def trash_many(paths: list[Path]) -> list[Path]:
    """Move several paths into the trash; return new locations."""
    return [trash_path(p) for p in paths]
