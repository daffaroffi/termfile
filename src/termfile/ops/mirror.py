"""Mirror a source directory into a destination (rsync-like subset).

Copies files that are missing or newer in the source, and optionally
deletes destination files not present in the source.
"""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class MirrorResult:
    """Outcome of a mirror run."""

    copied: list[Path] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)
    deleted: list[Path] = field(default_factory=list)
    bytes_copied: int = 0

    def summary(self) -> str:
        return (
            f"{len(self.copied)} copied, {len(self.skipped)} up-to-date, "
            f"{len(self.deleted)} removed, {self.bytes_copied} bytes"
        )


def _needs_copy(src: Path, dst: Path) -> bool:
    if not dst.exists():
        return True
    try:
        return src.stat().st_mtime > dst.stat().st_mtime or src.stat().st_size != dst.stat().st_size
    except OSError:
        return True


def mirror_tree(
    src_root: Path,
    dst_root: Path,
    delete_extra: bool = False,
    dry_run: bool = False,
) -> MirrorResult:
    """Copy newer/missing files from *src_root* into *dst_root*."""
    result = MirrorResult()
    src_root = Path(src_root)
    dst_root = Path(dst_root)
    if not dry_run:
        dst_root.mkdir(parents=True, exist_ok=True)

    for current, dirs, files in os.walk(src_root):
        rel = Path(current).relative_to(src_root)
        target_dir = dst_root / rel
        if not dry_run:
            target_dir.mkdir(parents=True, exist_ok=True)

        for name in files:
            src = Path(current) / name
            dst = target_dir / name
            if _needs_copy(src, dst):
                result.copied.append(src)
                if not dry_run:
                    shutil.copy2(src, dst)
                    result.bytes_copied += src.stat().st_size
            else:
                result.skipped.append(dst)

    if delete_extra:
        _delete_extras(dst_root, src_root, result, dry_run)
    return result


def _delete_extras(dst_root: Path, src_root: Path, result: MirrorResult, dry_run: bool) -> None:
    for current, dirs, files in os.walk(dst_root):
        rel = Path(current).relative_to(dst_root)
        src_dir = src_root / rel
        for name in files:
            src = src_dir / name
            if not src.exists():
                extra = Path(current) / name
                result.deleted.append(extra)
                if not dry_run:
                    extra.unlink()
