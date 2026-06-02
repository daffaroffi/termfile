"""Rendering helpers for the curses UI.

All functions take a curses window and a model; they are kept free of
application state so the Application class stays thin.
"""
from __future__ import annotations

from ..core.listing import KIND_DIR, KIND_LINK
from ..utils.humanize import human_size
from . import theme
from .columns import render_columns
from .model import FileListModel


def draw_header(win, model: FileListModel, view_name: str) -> None:
    import curses

    text = view_name + " | " + str(model.cwd)
    try:
        win.addnstr(0, 0, text, win.getmaxyx()[1] - 1, theme.attr(theme.PAIR_HEADER))
        win.bkgd(" ", theme.attr(theme.PAIR_HEADER))
    except curses.error:
        pass
    win.noutrefresh()


def draw_list(win, model: FileListModel, columns: list[str] | None = None) -> None:
    """Draw the entry list with selection and cursor highlighting."""
    import curses

    height, width = win.getmaxyx()
    win.erase()

    if not model.entries:
        try:
            msg = model.error or "(empty directory)"
            win.addnstr(height // 2, 0, msg, width - 1)
        except curses.error:
            pass
        win.noutrefresh()
        return

    top = max(0, model.cursor - height + 1)
    top = min(top, max(0, len(model.entries) - height))
    for row in range(height):
        index = top + row
        if index >= len(model.entries):
            break
        entry = model.entries[index]
        text = _entry_line(entry, width, columns)
        pair = _pair_for(entry, index in model.selected, index == model.cursor)
        try:
            win.addnstr(row, 0, text, width - 1, theme.attr(pair))
        except curses.error:
            pass
    win.noutrefresh()


def _pair_for(entry, selected: bool, cursor: bool) -> int:
    if selected:
        return theme.PAIR_SELECTED
    if cursor:
        return theme.PAIR_CURSOR
    if entry.kind == KIND_DIR:
        return theme.PAIR_DIR
    if entry.kind == KIND_LINK:
        return theme.PAIR_LINK
    if entry.name.startswith("."):
        return theme.PAIR_HIDDEN
    return theme.PAIR_FILE


def _entry_line(entry, width: int, columns: list[str] | None = None) -> str:
    mark = " "
    name = entry.name
    if not columns:
        size = human_size(entry.size) if not entry.is_dir else "<dir>"
        return f"{mark}{name:<{max(8, width - 24)}} {size:>10}"
    rendered = render_columns(entry)
    detail = "".join(
        f" {rendered[cid]:>{width}}" if rendered.get(cid) else ""
        for cid, width in (("mode", 11), ("size", 10), ("date", 16))
        if cid in columns
    )
    name_width = max(8, width - len(detail) - 1)
    return f"{mark}{name:<{name_width}}{detail}"


def draw_status(win, text: str, error: bool = False) -> None:
    import curses

    height, width = win.getmaxyx()
    try:
        pair = theme.PAIR_ERROR if error else theme.PAIR_STATUS
        win.addnstr(0, 0, text, width - 1, theme.attr(pair))
        win.bkgd(" ", theme.attr(pair))
    except curses.error:
        pass
    win.noutrefresh()


def draw_preview(win, lines: list[str]) -> None:
    """Render the text preview panel."""
    import curses

    height, width = win.getmaxyx()
    win.erase()
    for row, line in enumerate(lines[:height]):
        try:
            win.addnstr(row, 0, line, width - 1, theme.attr(theme.PAIR_PREVIEW))
        except curses.error:
            break
    win.noutrefresh()


def draw_help(win, lines: list[str]) -> None:
    """Render the help screen (scrollable)."""
    import curses

    height, width = win.getmaxyx()
    win.erase()
    for row, line in enumerate(lines[:height]):
        try:
            win.addnstr(row, 0, line, width - 1)
        except curses.error:
            break
    win.noutrefresh()


def draw_prompt(win, prefix: str, buffer: str, cursor: int) -> None:
    import curses

    height, width = win.getmaxyx()
    text = prefix + buffer
    try:
        win.addnstr(0, 0, text, width - 1, theme.attr(theme.PAIR_PROMPT))
    except curses.error:
        pass
    # keep the visible cursor within bounds
    x = min(prefix.__len__() + cursor, width - 1)
    try:
        win.move(0, x)
    except curses.error:
        pass
    win.noutrefresh()
