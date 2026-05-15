"""Prune old files: the server-admin 'find -mtime' equivalent."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CleanupOptions:
    """Tunables for a cleanup run."""

    older_than_days: int = 30
    max_size_bytes: int | None = None
    keep_newest: int | None = None  # keep N newest matches per directory
    pattern: str | None = None
    include_hidden: bool = False
    dry_run: bool = True


def prune_old_files(
    root: str | os.PathLike,
    options: CleanupOptions | None = None,
) -> list[Path]:
    """Return (and optionally delete) files older than the cutoff."""
    options = options or CleanupOptions()
    cutoff = time.time() - options.older_than_days * 86400
    candidates: list[Path] = []

    import fnmatch

    for current, dirs, files in os.walk(root):
        if not options.include_hidden:
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            files = [f for f in files if not f.startswith(".")]
        for name in files:
            if options.pattern and not fnmatch.fnmatch(name.lower(), options.pattern.lower()):
                continue
            full = Path(current) / name
            try:
                st = full.stat()
            except OSError:
                continue
            if st.st_mtime < cutoff:
                if options.max_size_bytes is not None and st.st_size > options.max_size_bytes:
                    continue
                candidates.append(full)

    if options.keep_newest and candidates:
        candidates = _keep_newest_per_dir(candidates, options.keep_newest)

    if not options.dry_run:
        for path in candidates:
            try:
                path.unlink()
            except OSError:
                continue
    return candidates


def _keep_newest_per_dir(candidates: list[Path], keep: int) -> list[Path]:
    """Keep only the *keep* newest candidates per parent directory."""
    by_dir: dict[Path, list[Path]] = {}
    for path in candidates:
        by_dir.setdefault(path.parent, []).append(path)
    kept: list[Path] = []
    for _dir, paths in by_dir.items():
        paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        kept.extend(paths[keep:])
    return kept


def total_prunable_size(candidates: list[Path]) -> int:
    """Sum of sizes of the candidates (for reporting)."""
    total = 0
    for path in candidates:
        try:
            total += path.stat().st_size
        except OSError:
            continue
    return total
