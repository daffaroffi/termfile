"""Screen layout computation for split panes (pure functions)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Rect:
    """A rectangular region: (y, x) top-left plus height/width."""

    y: int
    x: int
    height: int
    width: int

    @property
    def area(self) -> int:
        return self.height * self.width


def split_horizontal(total_height: int, total_width: int, preview_ratio: float = 0.35) -> tuple[Rect, Rect]:
    """Split a screen into main list + preview column.

    Returns (list_rect, preview_rect).
    """
    if preview_ratio <= 0:
        return (
            Rect(0, 0, total_height, total_width),
            Rect(0, 0, 0, 0),
        )
    preview_width = max(20, int(total_width * preview_ratio))
    list_width = max(10, total_width - preview_width)
    return (
        Rect(0, 0, total_height, list_width),
        Rect(0, list_width, total_height, preview_width),
    )


def header_band(total_height: int) -> tuple[int, int, int]:
    """Return (header_height, list_height, footer_height)."""
    header = 1
    footer = 2  # status + prompt lines
    body = max(1, total_height - header - footer)
    return header, body, footer


def visible_range(cursor: int, count: int, viewport: int) -> tuple[int, int]:
    """Return (top_index, bottom_index) for the visible window."""
    if count <= viewport:
        return 0, count
    top = max(0, min(cursor - viewport + 1, count - viewport))
    return top, top + viewport
