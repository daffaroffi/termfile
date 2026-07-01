"""Single-file gzip compression helpers.

Compress or decompress a file in streaming fashion so memory use stays
flat even for multi-gigabyte logs. Sizes are compared before and after
so callers can tell whether compression actually helped.
"""
from __future__ import annotations

import gzip
import shutil
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import PathError
from ..ops.atomic import atomic_write


@dataclass
class CompressionResult:
    """Outcome of a compress/decompress call."""

    source: Path
    dest: Path
    original_size: int
    final_size: int

    @property
    def ratio(self) -> float:
        if self.original_size <= 0:
            return 1.0
        return self.final_size / self.original_size


def _is_gzip(path: Path) -> bool:
    try:
        with open(path, "rb") as handle:
            return handle.read(2) == b"\x1f\x8b"
    except OSError:
        return False


def gzip_file(path: Path, level: int = 6) -> CompressionResult:
    """Compress ``path`` to ``path.gz``; returns the result info."""
    path = Path(path)
    if not path.is_file():
        raise PathError(f"not a file: {path}")
    dest = path.with_name(path.name + ".gz")
    original_size = path.stat().st_size
    if _is_gzip(path):
        raise PathError(f"{path.name} is already gzip compressed")
    with open(path, "rb") as source, gzip.open(dest, "wb", compresslevel=level) as out:
        shutil.copyfileobj(source, out, length=1024 * 1024)
    return CompressionResult(path, dest, original_size, dest.stat().st_size)


def gunzip_file(path: Path, dest: Path | None = None) -> CompressionResult:
    """Decompress ``path`` (``.gz``) next to the archive unless dest is set."""
    path = Path(path)
    if not path.is_file():
        raise PathError(f"not a file: {path}")
    if not _is_gzip(path):
        raise PathError(f"{path.name} is not a gzip file")
    if dest is None:
        if path.name.endswith(".gz"):
            dest = path.with_name(path.name[:-3])
        else:
            dest = path.with_name(path.name + ".out")
    original_size = path.stat().st_size
    with gzip.open(path, "rb") as source, open(dest, "wb") as out:
        shutil.copyfileobj(source, out, length=1024 * 1024)
    return CompressionResult(path, Path(dest), original_size, Path(dest).stat().st_size)


def gzip_bytes(data: bytes, level: int = 6) -> bytes:
    """Compress raw bytes; handy for pipeline stages."""
    return gzip.compress(data, compresslevel=level)


def gunzip_bytes(data: bytes) -> bytes:
    """Decompress raw gzip bytes."""
    return gzip.decompress(data)
