"""Color theme for the curses UI.

Colors are resolved lazily so importing this module never requires a
terminal; ``init_colors`` is only called inside the curses context.
"""
from __future__ import annotations

# Pair numbers (indexes into curses color pairs)
PAIR_DEFAULT = 0
PAIR_DIR = 1
PAIR_FILE = 2
PAIR_SELECTED = 3
PAIR_CURSOR = 4
PAIR_HIDDEN = 5
PAIR_LINK = 6
PAIR_STATUS = 7
PAIR_HEADER = 8
PAIR_ERROR = 9
PAIR_PROMPT = 10
PAIR_PREVIEW = 11
PAIR_MARK = 12

#: name -> (fg, bg) using curses color constants.
_THEME = {
    PAIR_DIR: ("cyan", "black"),
    PAIR_FILE: ("white", "black"),
    PAIR_SELECTED: ("black", "yellow"),
    PAIR_CURSOR: ("white", "blue"),
    PAIR_HIDDEN: ("dark_gray", "black"),
    PAIR_LINK: ("magenta", "black"),
    PAIR_STATUS: ("black", "cyan"),
    PAIR_HEADER: ("white", "blue"),
    PAIR_ERROR: ("red", "black"),
    PAIR_PROMPT: ("yellow", "black"),
    PAIR_PREVIEW: ("dark_gray", "black"),
    PAIR_MARK: ("red", "black"),
}


def color_name(name: str) -> int:
    """Map a color name to a curses constant."""
    import curses

    return {
        "black": curses.COLOR_BLACK,
        "red": curses.COLOR_RED,
        "green": curses.COLOR_GREEN,
        "yellow": curses.COLOR_YELLOW,
        "blue": curses.COLOR_BLUE,
        "magenta": curses.COLOR_MAGENTA,
        "cyan": curses.COLOR_CYAN,
        "white": curses.COLOR_WHITE,
        "dark_gray": curses.COLOR_BLACK,  # approximated
    }.get(name, curses.COLOR_WHITE)


def init_colors() -> None:
    """Initialize color pairs; call only inside curses.wrapper."""
    import curses

    if not curses.has_colors():
        return
    curses.start_color()
    curses.use_default_colors()
    for pair, (fg, bg) in _THEME.items():
        try:
            curses.init_pair(pair, color_name(fg), color_name(bg))
        except curses.error:
            pass


def attr(pair: int) -> int:
    """Return the curses attribute for a color pair."""
    import curses

    return curses.color_pair(pair)
