"""Simple tar-based backup and restore helpers.

Create timestamped backups of a directory tree into a backup folder
and restore from a backup archive. Uses streaming tar with the data
filter for safe extraction. No external dependencies.
"""
from __future__ import annotations

import tarfile
import time
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import TermfileError


@dataclass
class BackupResult:
    """Outcome of a backup or restore operation."""

    archive: Path
    entries: int = 0

    def summary(self) -> str:
        return f"{self.entries} entr{'y' if self.entries == 1 else 'ies'} in {self.archive.name}"


def timestamped_name(path: Path, prefix: str = "backup") -> str:
    """Build a ``prefix-YYYYmmdd-HHMMSS.tar.gz`` file name."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return f"{prefix}-{stamp}.tar.gz"


def create_backup(
    root: Path,
    backup_dir: Path,
    *,
    prefix: str = "backup",
    exclude: tuple[str, ...] = (),
) -> BackupResult:
    """Archive ``root`` into ``backup_dir`` with a timestamped name."""
    root = Path(root)
    backup_dir = Path(backup_dir)
    if not root.is_dir():
        raise TermfileError(f"backup root is not a directory: {root}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    archive = backup_dir / timestamped_name(root, prefix)
    count = 0
    with tarfile.open(archive, "w:gz") as tf:
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(root)
            if any(str(rel).startswith(ex) for ex in exclude):
                continue
            tf.add(path, arcname=rel.as_posix(), recursive=False)
            count += 1
    return BackupResult(archive=archive, entries=count)


def restore_backup(archive: Path, dest_dir: Path) -> BackupResult:
    """Extract a backup archive into ``dest_dir`` (created if missing)."""
    archive = Path(archive)
    dest_dir = Path(dest_dir)
    if not archive.is_file():
        raise TermfileError(f"backup archive not found: {archive}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tf:
        tf.extractall(dest_dir, filter="data")
        count = len(tf.getmembers())
    return BackupResult(archive=archive, entries=count)


def list_backups(backup_dir: Path, prefix: str = "backup") -> list[Path]:
    """Return backup archives in a directory, newest first."""
    backup_dir = Path(backup_dir)
    if not backup_dir.is_dir():
        return []
    return sorted(
        (p for p in backup_dir.iterdir() if p.name.startswith(prefix) and p.name.endswith(".tar.gz")),
        key=lambda p: p.name,
        reverse=True,
    )


def prune_backups(backup_dir: Path, keep: int = 7, prefix: str = "backup") -> list[Path]:
    """Delete oldest backups beyond ``keep``; returns removed paths."""
    backups = list_backups(backup_dir, prefix)
    removed: list[Path] = []
    for old in backups[keep:]:
        try:
            old.unlink()
            removed.append(old)
        except OSError:
            continue
    return removed
