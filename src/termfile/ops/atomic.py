"""Atomic file writes for crash-safe updates on servers.

Writes go to a temp file in the same directory first, then ``os.replace``
renames it into place, so readers never observe a half-written file and
the operation survives partial failures cleanly.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from ..core.errors import PathError


def atomic_write(path: str | Path, data: bytes, mode: int | None = None) -> Path:
    """Write *data* to *path* atomically; returns the path.

    The destination's parent directory must exist. If *mode* is given the
    resulting file is chmod'ed (default: the process umask applies).
    """
    target = Path(path)
    if not target.parent.is_dir():
        raise PathError(f"no such directory: {target.parent}")

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".tmp",
        dir=str(target.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(tmp_path, mode)
        os.replace(tmp_path, target)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise
    return target


def atomic_replace(
    src: str | Path,
    dst: str | Path,
    mode: int | None = None,
) -> Path:
    """Move *src* onto *dst* atomically (preserving content guarantees)."""
    src_path, dst_path = Path(src), Path(dst)
    if not src_path.exists():
        raise PathError(f"no such file: {src_path}")
    if mode is not None:
        os.chmod(src_path, mode)
    os.replace(src_path, dst_path)
    return dst_path


def atomic_append(path: str | Path, data: bytes) -> Path:
    """Append *data* to *path* with an fsync; not fully atomic but durable."""
    target = Path(path)
    with open(target, "ab") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    return target
