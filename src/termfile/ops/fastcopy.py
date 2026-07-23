"""Fast copy helpers for large files on modern filesystems.

Tries the Linux ``FICLONE`` reflink ioctl first (instant, space
efficient on btrfs/xfs), then ``copy_file_range`` (kernel-assisted),
and finally falls back to a chunked ``shutil`` copy. A progress
callback reports bytes copied so the TUI can show a bar.
"""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import PathError

_CHUNK = 1024 * 1024

try:
    import fcntl

    _FICLONE = 0x40049409  # FICLONE ioctl number on Linux
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]
    _FICLONE = None


@dataclass
class CopyStats:
    """Result of a fast copy operation."""

    bytes_copied: int
    method: str  # reflink | copy_file_range | stream

    def render(self) -> str:
        return f"{self.bytes_copied} bytes via {self.method}"


def _try_reflink(source: Path, dest: Path) -> bool:
    if fcntl is None or _FICLONE is None:
        return False
    try:
        with open(source, "rb") as src, open(dest, "wb") as dst:
            fcntl.ioctl(dst.fileno(), _FICLONE, src.fileno())
        return True
    except (OSError, ValueError):
        return False


def _try_copy_file_range(source: Path, dest: Path, max_bytes: int) -> int | None:
    """Kernel-assisted copy; returns bytes copied or None on failure."""
    total = 0
    try:
        with open(source, "rb") as src, open(dest, "wb") as dst:
            while total < max_bytes:
                try:
                    copied = os.copy_file_range(src.fileno(), dst.fileno(), _CHUNK)
                except (AttributeError, OSError):
                    return None
                if copied == 0:
                    break
                total += copied
        return total
    except OSError:
        return None


def fast_copy(
    source: str | Path,
    dest: str | Path,
    *,
    progress: callable = None,  # type: ignore[assignment]
) -> CopyStats:
    """Copy a file using the fastest available mechanism."""
    source = Path(source)
    dest = Path(dest)
    if not source.is_file():
        raise PathError(f"source is not a file: {source}")
    if _try_reflink(source, dest):
        size = source.stat().st_size
        return CopyStats(bytes_copied=size, method="reflink")

    size = source.stat().st_size
    copied = _try_copy_file_range(source, dest, size)
    if copied is not None:
        if progress:
            progress(copied, size)
        return CopyStats(bytes_copied=copied, method="copy_file_range")

    done = 0
    with open(source, "rb") as src, open(dest, "wb") as dst:
        while True:
            chunk = src.read(_CHUNK)
            if not chunk:
                break
            dst.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, size)
    return CopyStats(bytes_copied=done, method="stream")
