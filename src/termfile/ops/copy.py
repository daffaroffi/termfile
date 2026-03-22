"""Copy files and directories with overwrite control."""
from __future__ import annotations

import shutil
from pathlib import Path

from ..core.errors import DestinationExists, SourceNotFound
from ..core.paths import ensure_not_child, unique_name


def copy_path(
    src: Path,
    dst: Path,
    overwrite: bool = False,
    auto_rename: bool = False,
) -> Path:
    """Copy *src* to *dst*.

    - When *dst* exists and *overwrite* is False and *auto_rename* is
      False, raise :class:`DestinationExists`.
    - With *auto_rename*, the destination gets a ``name (1)`` suffix.
    - Directories are copied recursively with :func:`shutil.copytree`.
    """
    if not src.exists() and not src.is_symlink():
        raise SourceNotFound(f"no such file or directory: {src}")

    dst = Path(dst)
    if dst.exists() and not overwrite:
        if auto_rename:
            dst = unique_name(dst)
        else:
            raise DestinationExists(f"{dst} already exists")

    if src.is_dir():
        ensure_not_child(src, dst)
        shutil.copytree(src, dst, dirs_exist_ok=overwrite)
    else:
        shutil.copy2(src, dst)
    return dst


def copy_many(srcs: list[Path], dst_dir: Path, overwrite: bool = False) -> list[Path]:
    """Copy several sources into *dst_dir*; return created paths."""
    dst_dir = Path(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    for src in srcs:
        created.append(copy_path(src, dst_dir / src.name, overwrite=overwrite))
    return created
