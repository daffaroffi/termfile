"""Bulk text operations across many files.

Server-friendly helpers for applying a literal or regex replacement to a
set of files, normalizing line endings, and splitting or joining text
files without loading everything into memory.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import PathError
from ..ops.atomic import atomic_write


@dataclass
class ReplaceResult:
    """Summary of a bulk replacement run."""

    files_processed: int = 0
    files_changed: int = 0
    total_replacements: int = 0
    errors: list[str] = field(default_factory=list)

    def summary(self) -> str:
        base = (
            f"{self.files_changed} of {self.files_processed} file(s) changed, "
            f"{self.total_replacements} replacement(s)"
        )
        if self.errors:
            base += f", {len(self.errors)} error(s)"
        return base


def _iter_targets(root: Path, glob_pattern: str | None, max_bytes: int) -> list[Path]:
    """Resolve files under root, optionally filtered by a glob pattern."""
    if glob_pattern:
        targets = [p for p in root.glob(glob_pattern) if p.is_file()]
    else:
        targets = [p for p in root.iterdir() if p.is_file()]
    return [p for p in targets if p.stat().st_size <= max_bytes]


def replace_in_files(
    root: Path,
    needle: str,
    replacement: str,
    glob_pattern: str | None = None,
    *,
    regex: bool = False,
    max_bytes: int = 8 * 1024 * 1024,
) -> ReplaceResult:
    """Apply a find-and-replace to text files under ``root``."""
    root = Path(root)
    if not root.is_dir():
        raise PathError(f"not a directory: {root}")
    if not needle:
        raise ValueError("needle must not be empty")
    result = ReplaceResult()
    flags = re.MULTILINE if regex else 0
    pattern = re.compile(needle, flags) if regex else None

    for target in _iter_targets(root, glob_pattern, max_bytes):
        result.files_processed += 1
        try:
            original = target.read_text(encoding="utf-8", errors="replace")
            if pattern:
                updated, count = pattern.subn(replacement, original)
            else:
                count = original.count(needle)
                updated = original.replace(needle, replacement)
            if count:
                atomic_write(target, updated.encode("utf-8"))
                result.files_changed += 1
                result.total_replacements += count
        except OSError as exc:
            result.errors.append(f"{target.name}: {exc}")
    return result


def normalize_line_endings(path: Path, newline: str = "\n") -> int:
    """Rewrite a file using a consistent line ending; returns bytes written."""
    path = Path(path)
    if not path.is_file():
        raise PathError(f"not a file: {path}")
    if newline not in ("\n", "\r\n"):
        raise ValueError("newline must be '\\n' or '\\r\\n'")
    original = path.read_bytes()
    if b"\r\n" in original:
        cleaned = original.replace(b"\r\n", b"\n")
    else:
        cleaned = original
    if newline == "\r\n":
        cleaned = cleaned.replace(b"\n", b"\r\n")
    if cleaned != original:
        atomic_write(path, cleaned)
    return len(cleaned)


def split_file(path: Path, lines_per_chunk: int, prefix: str = "part") -> list[Path]:
    """Split a text file into numbered chunks of at most N lines each."""
    path = Path(path)
    if lines_per_chunk < 1:
        raise ValueError("lines_per_chunk must be positive")
    chunks: list[Path] = []
    current: list[str] = []
    index = 1
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            current.append(line)
            if len(current) >= lines_per_chunk:
                out = path.with_name(f"{prefix}{index:03d}.txt")
                out.write_text("".join(current), encoding="utf-8")
                chunks.append(out)
                current = []
                index += 1
    if current:
        out = path.with_name(f"{prefix}{index:03d}.txt")
        out.write_text("".join(current), encoding="utf-8")
        chunks.append(out)
    return chunks


def join_files(sources: list[Path], dest: Path) -> int:
    """Concatenate source files into a single destination file."""
    dest = Path(dest)
    total = 0
    with open(dest, "w", encoding="utf-8") as out:
        for source in sources:
            source = Path(source)
            if not source.is_file():
                raise PathError(f"not a file: {source}")
            with open(source, encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    out.write(line)
                    total += 1
    return total
