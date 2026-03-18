"""Filters applied to directory listings (hidden files, patterns)."""
from __future__ import annotations

import fnmatch
import re

from .listing import Entry


def is_hidden(entry: Entry) -> bool:
    """True for dotfiles (except ``.`` and ``..`` which are not listed)."""
    return entry.name.startswith(".")


def filter_hidden(entries: list[Entry], show_hidden: bool = False) -> list[Entry]:
    """Drop hidden entries unless *show_hidden* is set."""
    if show_hidden:
        return entries
    return [e for e in entries if not is_hidden(e)]


def matches_pattern(entry: Entry, pattern: str) -> bool:
    """True when *entry* matches a glob pattern (case-insensitive)."""
    if not pattern:
        return True
    return fnmatch.fnmatch(entry.name.lower(), pattern.lower())


def filter_pattern(entries: list[Entry], pattern: str | None) -> list[Entry]:
    """Keep only entries matching *pattern* (None or '' keeps everything)."""
    if not pattern:
        return entries
    return [e for e in entries if matches_pattern(e, pattern)]


def build_regex(needle: str) -> re.Pattern:
    """Build a case-insensitive escaped regex for substring search."""
    return re.compile(re.escape(needle), re.IGNORECASE)


def compile_glob(pattern: str) -> callable:
    """Return a matcher callable for a glob pattern."""
    lower = pattern.lower()

    def matcher(name: str) -> bool:
        return fnmatch.fnmatch(name.lower(), lower)

    return matcher
