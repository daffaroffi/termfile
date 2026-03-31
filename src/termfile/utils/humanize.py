"""Human-friendly formatting for sizes, dates and counts."""
from __future__ import annotations

import time

_UNITS = ("B", "KB", "MB", "GB", "TB", "PB")


def human_size(num: float | int | None, decimal: bool = False) -> str:
    """Format a byte count as ``1.5 MB`` (binary by default)."""
    if num is None:
        return "?"
    size = float(num)
    if size < 0:
        return "?"
    base = 1000.0 if decimal else 1024.0
    if size < base:
        return f"{int(size)} B"
    for unit in _UNITS[1:]:
        size /= base
        if size < base:
            return f"{size:.1f} {unit}"
    return f"{size:.1f} {_UNITS[-1]}"


def human_date(timestamp: float | None) -> str:
    """Format a unix timestamp as ``2026-08-12 14:30``."""
    if timestamp is None:
        return "?"
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(timestamp))


def human_date_short(timestamp: float | None) -> str:
    """Format a timestamp relative to today: date or ``HH:MM``."""
    if timestamp is None:
        return "?"
    now = time.localtime()
    ts = time.localtime(timestamp)
    if (now.tm_year, now.tm_mon, now.tm_mday) == (ts.tm_year, ts.tm_mon, ts.tm_mday):
        return time.strftime("%H:%M", ts)
    return time.strftime("%Y-%m-%d", ts)


def plural(count: int, singular: str, plural_form: str | None = None) -> str:
    """Simple pluralization helper."""
    if abs(count) == 1:
        return f"{count} {singular}"
    return f"{count} {plural_form or singular + 's'}"
