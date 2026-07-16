"""File timestamp operations.

Inspect and adjust atime/mtime/ctime for files and directories. Useful
for log grooming, test fixtures, and syncing metadata after bulk
operations.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import PathError


@dataclass
class Timestamps:
    """Access/modification/change times of a path."""

    atime: float
    mtime: float
    ctime: float

    def render(self) -> str:
        return (
            f"access {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.atime))}, "
            f"modified {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.mtime))}"
        )


def read_timestamps(path: str | Path) -> Timestamps:
    """Return the timestamps of a path."""
    path = Path(path)
    try:
        info = path.stat()
    except OSError as exc:
        raise PathError(f"cannot stat {path}: {exc}") from exc
    return Timestamps(atime=info.st_atime, mtime=info.st_mtime, ctime=info.st_ctime)


def set_mtime(path: str | Path, timestamp: float | None = None) -> Timestamps:
    """Set mtime (and atime) to ``timestamp`` or now; returns new values."""
    path = Path(path)
    if not path.exists():
        raise PathError(f"no such path: {path}")
    stamp = timestamp if timestamp is not None else time.time()
    try:
        os.utime(path, (stamp, stamp))
    except OSError as exc:
        raise PathError(f"cannot set mtime on {path}: {exc}") from exc
    return read_timestamps(path)


def set_mtime_from_reference(path: str | Path, reference: str | Path) -> Timestamps:
    """Copy mtime from another file (like ``touch -r``)."""
    ref = Path(reference)
    if not ref.exists():
        raise PathError(f"reference does not exist: {ref}")
    return set_mtime(Path(path), ref.stat().st_mtime)


def age_seconds(path: str | Path, *, now: float | None = None) -> float:
    """Seconds since the file was last modified."""
    info = read_timestamps(Path(path))
    return (now if now is not None else time.time()) - info.mtime


def is_older_than(path: str | Path, seconds: float, *, now: float | None = None) -> bool:
    """True when the file was last modified more than ``seconds`` ago."""
    return age_seconds(path, now=now) > seconds
