"""Batch renaming: regex substitution across many entries."""
from __future__ import annotations

import re
from pathlib import Path

from .rename import rename_path


class BatchRename:
    """Planned renames with collision detection."""

    def __init__(self):
        self.plans: list[tuple[Path, str]] = []

    def plan(self, paths: list[Path], pattern: str, replacement: str) -> int:
        """Plan renames applying *pattern* -> *replacement* to basenames.

        Returns the number of plans created (0 when nothing matches).
        """
        self.plans = []
        rx = re.compile(pattern)
        for path in paths:
            new_name = rx.sub(replacement, path.name)
            if new_name != path.name:
                self.plans.append((path, new_name))
        return len(self.plans)

    def collisions(self) -> list[tuple[Path, str]]:
        """Return plans whose target exists on disk or is produced twice."""
        targets: dict[Path, list[Path]] = {}
        for src, new in self.plans:
            targets.setdefault(src.parent / new, []).append(src)
        collisions: list[tuple[Path, str]] = []
        for target, srcs in targets.items():
            if len(srcs) > 1 or target.exists():
                for src in srcs:
                    collisions.append((src, target.name))
        return collisions

    def dry_run(self) -> list[tuple[str, str]]:
        return [(p.name, new) for p, new in self.plans]

    def apply(self, dry_run: bool = False) -> list[Path]:
        """Execute the planned renames; returns the created paths."""
        created: list[Path] = []
        for src, new_name in self.plans:
            if dry_run:
                continue
            created.append(rename_path(src, new_name, auto_rename=False))
        return created


def rename_numbered(paths: list[Path], template: str) -> list[Path]:
    """Rename *paths* to *template* with a zero-padded index.

    Template example: ``backup-{n}.log``.
    """
    from .rename import rename_many

    return rename_many(paths, template)
