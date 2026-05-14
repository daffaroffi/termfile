"""Unified diff generation between two files or texts."""
from __future__ import annotations

import difflib
from pathlib import Path


def diff_texts(a: str, b: str, label_a: str = "a", label_b: str = "b", n: int = 3) -> str:
    """Return a unified diff between two strings."""
    a_lines = a.splitlines()
    b_lines = b.splitlines()
    return "\n".join(
        difflib.unified_diff(a_lines, b_lines, fromfile=label_a, tofile=label_b, n=n)
    )


def diff_files(path_a: Path, path_b: Path, n: int = 3) -> str:
    """Return a unified diff between two files on disk."""
    text_a = path_a.read_text(encoding="utf-8", errors="replace")
    text_b = path_b.read_text(encoding="utf-8", errors="replace")
    return diff_texts(text_a, text_b, str(path_a), str(path_b), n)


def is_identical(path_a: Path, path_b: Path) -> bool:
    """Quick byte comparison; False when either file is unreadable."""
    try:
        return path_a.read_bytes() == path_b.read_bytes()
    except OSError:
        return False


def similarity(path_a: Path, path_b: Path) -> float:
    """Return a 0..1 similarity ratio using difflib SequenceMatcher."""
    try:
        a = path_a.read_text(encoding="utf-8", errors="replace")
        b = path_b.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()
