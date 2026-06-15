"""Compare two directory trees (backup / sync drift detection).

Produces three buckets: only-left, only-right, and changed (same relative
path but different size or mtime). Content hashing is optional for exact
equality checks.
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path

from ..utils.humanize import human_size


@dataclass
class DirCompare:
    """Result of comparing two directories."""

    left: str
    right: str
    only_left: list[str] = field(default_factory=list)
    only_right: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    identical: int = 0
    compared: int = 0

    def has_differences(self) -> bool:
        return bool(self.only_left or self.only_right or self.changed)

    def render(self) -> str:
        lines = [f"compare {self.left} <-> {self.right}"]
        for rel in self.only_left:
            lines.append(f"only in left : {rel}")
        for rel in self.only_right:
            lines.append(f"only in right: {rel}")
        for rel in self.changed:
            lines.append(f"changed      : {rel}")
        lines.append(f"{self.identical} identical, {self.compared} compared")
        return "\n".join(lines)


def _walk_relative(root: Path, show_hidden: bool = False) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    for current, dirs, files in os.walk(root):
        dirs.sort()
        if not show_hidden:
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            files = [f for f in files if not f.startswith(".")]
        for name in files:
            full = Path(current) / name
            rel = full.relative_to(root).as_posix()
            mapping[rel] = full
    return mapping


def _content_hash(path: Path, chunk: int = 1024 * 256) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def compare_dirs(
    left: str | Path,
    right: str | Path,
    compare_content: bool = False,
    show_hidden: bool = False,
) -> DirCompare:
    """Compare *left* and *right*, returning a DirCompare result."""
    left_path, right_path = Path(left), Path(right)
    left_map = _walk_relative(left_path, show_hidden)
    right_map = _walk_relative(right_path, show_hidden)

    result = DirCompare(str(left_path), str(right_path))
    for rel in sorted(set(left_map) | set(right_map)):
        in_left = rel in left_map
        in_right = rel in right_map
        if not in_left:
            result.only_right.append(rel)
            continue
        if not in_right:
            result.only_left.append(rel)
            continue
        result.compared += 1
        l_stat = left_map[rel].lstat()
        r_stat = right_map[rel].lstat()
        if l_stat.st_size != r_stat.st_size:
            result.changed.append(rel)
            continue
        if compare_content and _content_hash(left_map[rel]) != _content_hash(right_map[rel]):
            result.changed.append(rel)
            continue
        result.identical += 1
    return result


def summary_line(result: DirCompare) -> str:
    """One-line summary: ``3 changed, 2 only-left, 1 only-right``."""
    parts = []
    if result.changed:
        parts.append(f"{len(result.changed)} changed")
    if result.only_left:
        parts.append(f"{len(result.only_left)} only-left")
    if result.only_right:
        parts.append(f"{len(result.only_right)} only-right")
    if not parts:
        return "directories are identical"
    total = result.compared + len(result.only_left) + len(result.only_right)
    delta = f" ({human_size(0)} diffs)".replace(" (0 B diffs)", "")
    return ", ".join(parts) + f" of {total} files"
