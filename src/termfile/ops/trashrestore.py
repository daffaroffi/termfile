"""Restore files from the freedesktop trash.

Reads ``.trashinfo`` metadata (path + deletion date), resolves the stored
original location, and moves the file back. Collisions get a unique name
instead of overwriting anything.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import TermfileError
from .conflicts import unique_name

TRASH_DIR = ".local/share/Trash"
FILES_DIR = "files"
INFO_DIR = "info"


@dataclass
class TrashItem:
    """A single entry living in the trash."""

    original: Path  # absolute original location
    deleted_at: float
    trash_file: Path  # the actual data file in Trash/files

    @property
    def name(self) -> str:
        return self.trash_file.name


def _parse_trashinfo(content: str) -> tuple[Path, float]:
    path_value = ""
    date_value = 0.0
    for line in content.splitlines():
        if line.startswith("Path="):
            import urllib.parse

            path_value = urllib.parse.unquote(line[len("Path="):])
        elif line.startswith("DeletionDate="):
            try:
                date_value = time.mktime(
                    time.strptime(line[len("DeletionDate="):].strip(), "%Y-%m-%dT%H:%M:%S")
                )
            except ValueError:
                date_value = 0.0
    if not path_value:
        raise TermfileError("invalid trashinfo: missing Path")
    return Path(path_value), date_value


def list_trash(trash_dir: str | Path | None = None) -> list[TrashItem]:
    """List trash contents (absolute original paths, newest first)."""
    root = Path(trash_dir) if trash_dir else Path.home() / TRASH_DIR
    files_dir = root / FILES_DIR
    info_dir = root / INFO_DIR
    items: list[TrashItem] = []
    if not files_dir.is_dir():
        return items
    for info_file in sorted(info_dir.glob("*.trashinfo")):
        data_name = info_file.name[: -len(".trashinfo")]
        data_file = files_dir / data_name
        if not data_file.exists():
            continue
        try:
            original, deleted_at = _parse_trashinfo(info_file.read_text(encoding="utf-8", errors="replace"))
        except (OSError, TermfileError):
            continue
        items.append(TrashItem(original, deleted_at, data_file))
    items.sort(key=lambda item: item.deleted_at, reverse=True)
    return items


def restore_item(item: TrashItem, force_original: bool = True) -> Path:
    """Move *item* back to its original location (unique name on collision).

    When *force_original* is False the file is restored into the current
    working directory instead.
    """
    if not item.trash_file.exists():
        raise TermfileError(f"trash data missing: {item.trash_file}")
    destination = item.original
    if not force_original:
        destination = Path.cwd() / item.trash_file.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination = unique_name(destination)
    os.replace(item.trash_file, destination)
    info = item.trash_file.parent.parent / INFO_DIR / f"{item.trash_file.name}.trashinfo"
    try:
        if info.exists():
            info.unlink()
    except OSError:
        pass
    return destination
