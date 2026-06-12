"""Collision-safe destination naming.

When a target path already exists, operations can request a unique name
instead of overwriting: ``report.txt`` becomes ``report (1).txt``,
``report (2).txt``, and so on. This mirrors common desktop-manager
behaviour and keeps backups safe.
"""
from __future__ import annotations

import re
from pathlib import Path

_INDEXED = re.compile(r"^(?P<stem>.*) \((?P<index>\d+)\)(?P<suffix>.*)$")


def split_name(name: str) -> tuple[str, str]:
    """Split ``name.ext`` into (stem, suffix-with-dot); suffix may be empty."""
    path = Path(name)
    return path.stem, path.suffix


def unique_name(target: str | Path, exists: bool | None = None) -> Path:
    """Return a non-colliding path next to *target*.

    If the target does not exist yet it is returned unchanged. Otherwise a
    `` (1)`` / `` (2)`` style index is appended (or incremented).
    """
    target = Path(target)
    if exists is None:
        exists = target.exists()
    if not exists:
        return target

    stem, suffix = split_name(target.name)
    match = _INDEXED.match(stem)
    if match:
        stem = match.group("stem")
        counter = int(match.group("index")) + 1
        start = counter
    else:
        start = 1

    for index in range(start, start + 10_000):
        candidate = target.parent / f"{stem} ({index}){suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"cannot find a free name for {target}")


def unique_many(directory: str | Path, names: list[str]) -> list[Path]:
    """Map *names* inside *directory* to collision-free paths.

    Names that collide with each other (not just with existing files)
    are indexed independently, e.g. two ``a.txt`` entries become
    ``a (1).txt`` and ``a (2).txt``.
    """
    directory = Path(directory)
    planned: set[str] = set()
    result: list[Path] = []
    for name in names:
        candidate = unique_name(directory / name)
        while candidate.exists() or candidate.name in planned:
            candidate = unique_name(candidate, exists=True)
        planned.add(candidate.name)
        result.append(candidate)
    return result
