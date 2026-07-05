"""Filesystem inspection helpers.

Reports free/used space, inode usage, and (on POSIX) mount point
information. Pure Python, works everywhere ``shutil.disk_usage`` does,
with graceful degradation for unsupported features.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import TermfileError
from ..utils.humanize import human_size


@dataclass
class DiskUsage:
    """Free/total space numbers for a directory."""

    total: int
    used: int
    free: int

    @property
    def percent_used(self) -> float:
        if self.total <= 0:
            return 0.0
        return self.used / self.total * 100.0

    def render(self) -> str:
        return (
            f"{human_size(self.used)} used of {human_size(self.total)} "
            f"({self.percent_used:.0f}%), {human_size(self.free)} free"
        )


@dataclass
class InodeUsage:
    """Inode counters when the platform reports them."""

    total: int
    used: int
    free: int

    def render(self) -> str:
        return f"{self.used} inodes used of {self.total} ({self.free} free)"


def disk_usage(path: str | Path) -> DiskUsage:
    """Return disk usage for the filesystem containing ``path``."""
    try:
        usage = shutil.disk_usage(str(path))
    except OSError as exc:
        raise TermfileError(f"cannot stat filesystem at {path}: {exc}") from exc
    return DiskUsage(total=usage.total, used=usage.used, free=usage.free)


def inode_usage(path: str | Path) -> InodeUsage | None:
    """Return inode usage via ``os.statvfs`` or None when unsupported."""
    path = str(path)
    try:
        info = os.statvfs(path)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return None
    total = info.f_files
    free = info.f_ffree
    return InodeUsage(total=total, used=total - free, free=free)


def largest_subdirectories(root: str | Path, limit: int = 10) -> list[tuple[str, int]]:
    """Return the largest immediate subdirectories with their sizes."""
    root = Path(root)
    if not root.is_dir():
        raise TermfileError(f"not a directory: {root}")
    sizes: list[tuple[str, int]] = []
    for child in root.iterdir():
        if not child.is_dir():
            continue
        total = 0
        for sub in child.rglob("*"):
            try:
                if sub.is_file():
                    total += sub.stat().st_size
            except OSError:
                continue
        sizes.append((child.name, total))
    sizes.sort(key=lambda item: item[1], reverse=True)
    return sizes[:limit]


def mount_point(path: str | Path) -> str:
    """Return the mount point that contains ``path`` (best effort)."""
    current = Path(path).resolve()
    if not current.exists():
        current = current.parent
    while not os.path.ismount(str(current)) and current.parent != current:
        current = current.parent
    return str(current)


import os  # noqa: E402  (kept here for clarity near inode_usage)
