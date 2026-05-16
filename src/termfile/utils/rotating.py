"""Size-based log rotation (like logrotate without the daemon)."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class RotationResult:
    """Outcome of a rotation run."""

    rotated: list[Path] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)
    freed_bytes: int = 0


def rotate_log(
    log_path: Path,
    max_size_bytes: int = 10 * 1024 * 1024,
    keep: int = 5,
    suffix: str = "",  # legacy parameter, kept for compatibility
) -> RotationResult:
    """Rotate *log_path* when it exceeds *max_size_bytes*.

    Uses the classic numeric scheme: ``app.log`` -> ``app.1.log`` ->
    ``app.2.log``, removing generations beyond *keep* (logrotate style).
    """
    result = RotationResult()
    path = Path(log_path)
    if not path.exists():
        return result
    size = path.stat().st_size
    if size < max_size_bytes:
        result.skipped.append(path)
        return result

    stem = path.stem
    ext = path.suffix

    # Shift existing rotations down: N -> N+1
    for index in range(keep - 1, 0, -1):
        old = path.parent / f"{stem}.{index}{ext}"
        newer = path.parent / f"{stem}.{index + 1}{ext}"
        if newer.exists():
            result.freed_bytes += newer.stat().st_size
            newer.unlink()
        if old.exists():
            os.replace(old, newer)

    # The live file becomes generation 1
    rotated = path.parent / f"{stem}.1{ext}"
    os.replace(path, rotated)
    result.rotated.append(rotated)
    return result


def truncate_log(path: Path) -> int:
    """Truncate a log file; returns bytes freed."""
    path = Path(path)
    if not path.exists():
        return 0
    size = path.stat().st_size
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("")
    return size
