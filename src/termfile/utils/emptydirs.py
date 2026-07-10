"""Empty directory discovery and cleanup.

Walks a tree, finds directories that contain no files (recursively),
and can optionally remove them bottom-up. Common housekeeping task on
servers after rsync or app deployments leave empty folder skeletons.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import TermfileError


@dataclass
class EmptyDirResult:
    """Findings of an empty-directory scan."""

    empty: list[Path] = field(default_factory=list)
    removed: list[Path] = field(default_factory=list)

    def summary(self) -> str:
        base = f"{len(self.empty)} empty director{'y' if len(self.empty) == 1 else 'ies'}"
        if self.removed:
            base += f", removed {len(self.removed)}"
        return base


def find_empty_dirs(root: Path) -> list[Path]:
    """Return directories under root that contain no files (recursively)."""
    root = Path(root)
    if not root.is_dir():
        raise TermfileError(f"not a directory: {root}")
    empty: list[Path] = []

    def _walk(path: Path) -> bool:
        """Return True when the subtree rooted at path has no files."""
        contains_file = False
        try:
            for child in path.iterdir():
                is_symlink = child.is_symlink()
                if child.is_dir() and not is_symlink:
                    if not _walk(child):
                        contains_file = True
                    else:
                        empty.append(child)
                elif child.is_file() or is_symlink:
                    contains_file = True
        except OSError:
            contains_file = True  # unreadable dirs are never "safe to remove"
        return not contains_file

    _walk(root)
    return empty


def prune_empty_dirs(root: Path, *, dry_run: bool = True) -> EmptyDirResult:
    """Remove empty directories bottom-up; ``dry_run`` only lists them."""
    empty = find_empty_dirs(root)
    result = EmptyDirResult(empty=empty)
    if dry_run:
        return result
    # deepest-first so nested empties collapse cleanly
    for target in sorted(empty, key=lambda p: len(p.parts), reverse=True):
        try:
            target.rmdir()
            result.removed.append(target)
        except OSError:
            continue
    return result


def remove_single_empty_dirs(root: Path, *, dry_run: bool = True) -> EmptyDirResult:
    """Only remove directories that are *immediately* empty (no recursion)."""
    root = Path(root)
    if not root.is_dir():
        raise TermfileError(f"not a directory: {root}")
    candidates = [
        child
        for child in root.iterdir()
        if child.is_dir() and not child.is_symlink() and not any(child.iterdir())
    ]
    result = EmptyDirResult(empty=candidates)
    if not dry_run:
        for target in candidates:
            try:
                target.rmdir()
                result.removed.append(target)
            except OSError:
                continue
    return result
