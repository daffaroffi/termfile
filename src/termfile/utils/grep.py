"""Content search (grep) across text files."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

_MAX_LINE_LENGTH = 4000  # skip absurd lines in binary-ish files


@dataclass
class GrepMatch:
    """A single matching line."""

    path: Path
    line_number: int
    text: str

    def render(self, max_chars: int = 160) -> str:
        text = self.text.rstrip("\n")
        if len(text) > max_chars:
            text = text[: max_chars - 3] + "..."
        return f"{self.path}:{self.line_number}:{text}"


@dataclass
class GrepOptions:
    max_results: int = 500
    case_sensitive: bool = False
    regex: bool = False
    include_hidden: bool = False
    skip_binary: bool = True


def build_grep_matcher(needle: str, options: GrepOptions):
    if options.regex:
        flags = 0 if options.case_sensitive else re.IGNORECASE
        rx = re.compile(needle, flags)
        return lambda line: bool(rx.search(line))
    if options.case_sensitive:
        return lambda line: needle in line
    low = needle.lower()
    return lambda line: low in line.lower()


def _looks_binary(chunk: bytes) -> bool:
    return b"\x00" in chunk[:1024]


def grep_files(
    root: str | os.PathLike,
    needle: str,
    pattern: str | None = None,
    options: GrepOptions | None = None,
) -> list[GrepMatch]:
    """Search file contents under *root* for *needle*.

    *pattern* (optional) is a glob used to filter candidate filenames,
    e.g. ``*.log``.
    """
    options = options or GrepOptions()
    matcher = build_grep_matcher(needle, options)
    results: list[GrepMatch] = []
    root_path = Path(root)

    try:
        for current, dirs, files in os.walk(root_path):
            if not options.include_hidden:
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                files = [f for f in files if not f.startswith(".")]
            for name in files:
                if pattern and not _fnmatch(name, pattern):
                    continue
                full = Path(current) / name
                try:
                    with open(full, "rb") as handle:
                        first = handle.read(1024)
                        if options.skip_binary and _looks_binary(first):
                            continue
                        handle.seek(0)
                        for line_number, raw in enumerate(handle, start=1):
                            if len(raw) > _MAX_LINE_LENGTH:
                                continue
                            try:
                                line = raw.decode("utf-8", errors="replace")
                            except Exception:
                                continue
                            if matcher(line):
                                results.append(GrepMatch(full, line_number, line))
                                if len(results) >= options.max_results:
                                    return results
                except OSError:
                    continue
    except OSError as exc:
        from ..core.errors import SearchError

        raise SearchError(f"grep failed: {exc}") from exc
    return results


def _fnmatch(name: str, pattern: str) -> bool:
    import fnmatch

    return fnmatch.fnmatch(name.lower(), pattern.lower())
