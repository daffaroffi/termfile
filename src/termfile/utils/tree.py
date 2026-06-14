"""Directory tree rendering (``tree``-style text output)."""
from __future__ import annotations

import os
from pathlib import Path

_BRANCH = "\u251c\u2500\u2500 "  # ├──
_LAST = "\u2514\u2500\u2500 "  # └──
_VERT = "\u2502   "  # │
_SPACE = "    "


def build_tree(
    root: str | Path,
    max_depth: int | None = None,
    show_hidden: bool = False,
    max_entries: int = 1000,
) -> list[str]:
    """Return the tree lines for *root* (without the root header)."""
    root = Path(root)
    lines: list[str] = []
    counter = {"n": 0}

    def walk(directory: Path, prefix: str, depth: int) -> None:
        if max_depth is not None and depth > max_depth:
            return
        try:
            entries = sorted(
                directory.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except OSError:
            return
        if not show_hidden:
            entries = [e for e in entries if not e.name.startswith(".")]
        for index, entry in enumerate(entries):
            if counter["n"] >= max_entries:
                lines.append(f"{prefix}{_LAST}... (truncated)")
                return
            is_last = index == len(entries) - 1
            connector = _LAST if is_last else _BRANCH
            lines.append(f"{prefix}{connector}{entry.name}")
            counter["n"] += 1
            if entry.is_dir() and not entry.is_symlink():
                walk(entry, prefix + (_SPACE if is_last else _VERT), depth + 1)

    walk(root, "", 0)
    return lines


def tree_text(
    root: str | Path,
    max_depth: int | None = None,
    show_hidden: bool = False,
) -> str:
    """Return the full tree output including the root header line."""
    root = Path(root)
    header = f"{root}"
    lines = build_tree(root, max_depth=max_depth, show_hidden=show_hidden)
    return "\n".join([header] + lines)
