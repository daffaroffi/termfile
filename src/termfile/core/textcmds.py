"""Text inspection helpers backing the :wc, :tail, :head, :cat commands."""
from __future__ import annotations

from pathlib import Path


def read_lines(path: Path, max_bytes: int = 256 * 1024) -> list[str]:
    """Read up to *max_bytes* as lines (UTF-8 tolerant)."""
    if not path.exists():
        raise FileNotFoundError(path)
    data = path.read_bytes()[:max_bytes]
    text = data.decode("utf-8", errors="replace")
    return text.splitlines()


def head_lines(path: Path, count: int = 10) -> list[str]:
    return read_lines(path)[:count]


def tail_lines(path: Path, count: int = 10) -> list[str]:
    return read_lines(path)[-count:]


def word_count(path: Path) -> dict:
    """Count lines, words and bytes of a text file."""
    data = path.read_bytes()
    text = data.decode("utf-8", errors="replace")
    return {
        "lines": text.count("\n"),
        "words": len(text.split()),
        "bytes": len(data),
    }


def cat_text(path: Path, max_bytes: int = 16 * 1024) -> str:
    """Return up to *max_bytes* of a file as text."""
    data = path.read_bytes()[:max_bytes]
    return data.decode("utf-8", errors="replace")


def grep_stdin_style(needle: str, lines: list[str]) -> list[tuple[int, str]]:
    """Line-numbered matches of *needle* in *lines* (case-insensitive)."""
    low = needle.lower()
    return [(i + 1, line) for i, line in enumerate(lines) if low in line.lower()]
