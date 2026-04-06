"""Create and extract zip/tar archives using the stdlib.

``make_archive`` uses :func:`shutil.make_archive` under the hood so it
supports zip, gztar, bztar and xztar formats.
"""
from __future__ import annotations

import shutil
import tarfile
import zipfile
from pathlib import Path

from ..core.errors import ArchiveError

_SUPPORTED = ("zip", "gztar", "bztar", "xztar", "tar")


def make_archive(sources: list[Path], dest_path: Path, fmt: str = "zip") -> Path:
    """Create an archive at *dest_path* containing *sources*.

    ``fmt`` may be ``zip``, ``gztar``, ``bztar``, ``xztar`` or ``tar``.
    """
    if fmt not in _SUPPORTED:
        raise ArchiveError(f"unsupported archive format: {fmt}")
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "zip":
        _zip_sources(sources, dest_path)
    else:
        _tar_sources(sources, dest_path, fmt)
    return dest_path


def _zip_sources(sources: list[Path], dest_path: Path) -> None:
    try:
        with zipfile.ZipFile(dest_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for src in sources:
                src = Path(src)
                if src.is_dir():
                    for current, _dirs, files in _walk(src):
                        for name in files:
                            full = Path(current) / name
                            zf.write(full, full.relative_to(src.parent))
                else:
                    zf.write(src, src.name)
    except OSError as exc:
        raise ArchiveError(f"zip failed: {exc}") from exc


_TAR_MODES = {
    "gztar": "w:gz",
    "bztar": "w:bz2",
    "xztar": "w:xz",
    "tar": "w",
}


def _tar_sources(sources: list[Path], dest_path: Path, fmt: str) -> None:
    mode = _TAR_MODES[fmt]
    try:
        with tarfile.open(dest_path, mode) as tf:
            for src in sources:
                tf.add(src, arcname=src.name, recursive=True)
    except (OSError, tarfile.TarError) as exc:
        raise ArchiveError(f"tar failed: {exc}") from exc


def extract_archive(archive: Path, dest_dir: Path) -> Path:
    """Extract *archive* into *dest_dir* (created if missing)."""
    archive = Path(archive)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    if archive.suffix == ".zip" or zipfile.is_zipfile(archive):
        try:
            with zipfile.ZipFile(archive) as zf:
                zf.extractall(dest_dir)
        except OSError as exc:
            raise ArchiveError(f"zip extraction failed: {exc}") from exc
        return dest_dir

    if tarfile.is_tarfile(archive):
        try:
            with tarfile.open(archive) as tf:
                try:
                    # 'data' filter (Python 3.12+) blocks path traversal
                    tf.extractall(dest_dir, filter="data")
                except TypeError:
                    tf.extractall(dest_dir)
        except (OSError, tarfile.TarError) as exc:
            raise ArchiveError(f"tar extraction failed: {exc}") from exc
        return dest_dir

    raise ArchiveError(f"unsupported archive: {archive.name}")


def _walk(root: Path):
    for current, dirs, files in __import__("os").walk(root):
        yield Path(current), dirs, files
