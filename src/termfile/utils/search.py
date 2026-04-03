"""Filename search (find) across a directory tree."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import SearchError


@dataclass
class SearchOptions:
    """Tunables for a filename search."""

    max_results: int = 1000
    case_sensitive: bool = False
    regex: bool = False
    include_hidden: bool = False
    dirs_only: bool = False
    files_only: bool = False
    max_depth: int | None = None


def build_matcher(needle: str, options: SearchOptions):
    """Return a callable(name) -> bool for the search needle."""
    if options.regex:
        flags = 0 if options.case_sensitive else re.IGNORECASE
        rx = re.compile(needle, flags)
        return lambda name: bool(rx.search(name))
    if options.case_sensitive:
        return lambda name: needle in name
    low = needle.lower()
    return lambda name: low in name.lower()


def find_files(root: str | os.PathLike, needle: str, options: SearchOptions | None = None) -> list[Path]:
    """Walk *root* and return paths whose basename matches *needle*."""
    options = options or SearchOptions()
    matcher = build_matcher(needle, options)
    results: list[Path] = []
    root_path = Path(root)

    try:
        for current, dirs, files in os.walk(root_path):
            current = Path(current)
            depth = current.relative_to(root_path).parts.__len__()
            if options.max_depth is not None and depth >= options.max_depth:
                dirs[:] = []
            if not options.include_hidden:
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                files = [f for f in files if not f.startswith(".")]

            candidates: list[str] = []
            if not options.files_only:
                candidates.extend(dirs)
            if not options.dirs_only:
                candidates.extend(files)

            for name in candidates:
                if matcher(name):
                    results.append(Path(current) / name)
                    if len(results) >= options.max_results:
                        return results
            if len(results) >= options.max_results:
                return results
    except OSError as exc:
        raise SearchError(f"search failed: {exc}") from exc
    return results


def search_breadth_first(root: Path, needle: str, max_results: int = 100) -> list[Path]:
    """Breadth-first search: shallower matches surface first."""
    from collections import deque

    options = SearchOptions(max_results=max_results)
    matcher = build_matcher(needle, options)
    results: list[Path] = []
    queue = deque([root])
    visited = 0
    while queue and len(results) < max_results:
        current = queue.popleft()
        visited += 1
        if visited > 100_000:
            break
        try:
            for child in sorted(current.iterdir()):
                if not options.include_hidden and child.name.startswith("."):
                    continue
                if matcher(child.name):
                    results.append(child)
                if child.is_dir() and len(results) < max_results:
                    queue.append(child)
        except OSError:
            continue
    return results
