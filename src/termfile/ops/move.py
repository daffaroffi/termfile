"""Move/rename files and directories with overwrite control."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from ..core.errors import DestinationExists, SourceNotFound
from ..core.paths import ensure_not_child, unique_name


def move_path(
    src: Path,
    dst: Path,
    overwrite: bool = False,
    auto_rename: bool = False,
) -> Path:
    """Move *src* to *dst* (cross-device moves fall back to copy+delete)."""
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

    try:
        os.rename(src, dst)
    except OSError:
        # Cross-filesystem: copy then remove the source.
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
            shutil.rmtree(src)
        else:
            shutil.copy2(src, dst)
            src.unlink()
    return dst


def move_many(srcs: list[Path], dst_dir: Path, overwrite: bool = False) -> list[Path]:
    """Move several sources into *dst_dir*; return created paths."""
    dst_dir = Path(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    for src in srcs:
        created.append(move_path(src, dst_dir / src.name, overwrite=overwrite))
    return created
