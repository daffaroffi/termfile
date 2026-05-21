"""Find duplicate files using progressive hashing (size -> hash)."""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path

_CHUNK = 1024 * 256


@dataclass
class DupeGroup:
    """Files that share the same content."""

    size: int
    paths: list[Path] = field(default_factory=list)


@dataclass
class DupeResult:
    """Outcome of a duplicate scan."""

    groups: list[DupeGroup] = field(default_factory=list)
    scanned: int = 0
    hashed_bytes: int = 0

    def total_duplicates(self) -> int:
        return sum(len(g.paths) - 1 for g in self.groups)

    def reclaimable_bytes(self) -> int:
        return sum(g.size * (len(g.paths) - 1) for g in self.groups)


def _partial_hash(path: Path, length: int = 4096) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        digest.update(handle.read(length))
    return digest.hexdigest()


def _full_hash(path: Path, on_progress=None) -> str:
    digest = hashlib.sha256()
    total = path.stat().st_size
    read = 0
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
            read += len(chunk)
            if on_progress:
                on_progress(read, total)
    return digest.hexdigest()


def find_duplicates(
    root: str | os.PathLike,
    min_size: int = 0,
    max_results: int = 200,
) -> DupeResult:
    """Scan *root* for files with identical content."""
    result = DupeResult()
    root_path = Path(root)

    by_size: dict[int, list[Path]] = {}
    for current, _dirs, files in os.walk(root_path):
        for name in files:
            full = Path(current) / name
            try:
                size = full.stat().st_size
            except OSError:
                continue
            if size < min_size:
                continue
            by_size.setdefault(size, []).append(full)
            result.scanned += 1

    # Group by partial hash first, then full hash.
    candidates: list[tuple[int, str, Path]] = []
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        for path in paths:
            candidates.append((size, _partial_hash(path), path))

    by_partial: dict[tuple[int, str], list[Path]] = {}
    for size, partial, path in candidates:
        by_partial.setdefault((size, partial), []).append(path)

    for (size, _partial), paths in by_partial.items():
        if len(paths) < 2:
            continue
        by_full: dict[str, list[Path]] = {}
        for path in paths:
            result.hashed_bytes += size
            by_full.setdefault(_full_hash(path), []).append(path)
        for full_hash, group_paths in by_full.items():
            if len(group_paths) > 1:
                result.groups.append(DupeGroup(size=size, paths=group_paths))
                if result.total_duplicates() >= max_results:
                    return result
    return result
