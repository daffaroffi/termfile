"""The file-list view model: pure state, no curses.

Holds the current directory, the visible entries, the cursor position,
and the multi-selection set. The TUI renders this model; tests exercise
it directly.
"""
from __future__ import annotations

from pathlib import Path

from ..config.defaults import Settings
from ..core.errors import TermfileError
from ..core.filters import filter_hidden, filter_pattern
from ..core.listing import Entry, list_dir
from ..core.sorting import SORT_NAME, sort_entries


class FileListModel:
    """State for a single directory pane."""

    def __init__(self, cwd: str | Path, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.cwd: Path = Path(cwd)
        self.entries: list[Entry] = []
        self.cursor: int = 0
        self.selected: set[int] = set()  # indices into entries
        self.filter: str = ""
        self.filter_substring: bool = False  # True when filter is a substring match
        self.error: str | None = None
        self._selection_anchor: int | None = None

    # -- directory management ------------------------------------------------

    def reload(self) -> None:
        """Reload the current directory, preserving the cursor entry."""
        try:
            target = self.cursor_entry().name if self.entries else None
        except IndexError:
            target = None
        try:
            raw = list_dir(self.cwd)
        except TermfileError as exc:
            self.error = str(exc)
            self.entries = []
            self.cursor = 0
            return
        self.error = None
        visible = filter_hidden(raw, self.settings.show_hidden)
        if self.filter_substring:
            query = self.filter.lower()
            visible = [e for e in visible if query in e.name.lower()]
        else:
            visible = filter_pattern(visible, self.filter)
        self.entries = sort_entries(visible, self.settings.sort_mode)
        self.cursor = self._index_of_name(target) if target else 0
        self.selected = {i for i in self.selected if i < len(self.entries)}
        self._clamp_cursor()

    def _index_of_name(self, name: str) -> int:
        for index, entry in enumerate(self.entries):
            if entry.name == name:
                return index
        return 0

    def _clamp_cursor(self) -> None:
        if self.entries:
            self.cursor = max(0, min(self.cursor, len(self.entries) - 1))
        else:
            self.cursor = 0

    def cd(self, path: str | Path) -> None:
        """Change directory; falls back to the previous dir on failure."""
        candidate = Path(path)
        if candidate.is_dir():
            self.cwd = candidate
            self.reload()

    # -- navigation ----------------------------------------------------------

    def cursor_entry(self) -> Entry | None:
        if not self.entries:
            return None
        return self.entries[self.cursor]

    def move_up(self, amount: int = 1) -> None:
        self.cursor = max(0, self.cursor - amount)

    def move_down(self, amount: int = 1) -> None:
        if self.entries:
            self.cursor = min(len(self.entries) - 1, self.cursor + amount)

    def move_top(self) -> None:
        self.cursor = 0

    def move_bottom(self) -> None:
        if self.entries:
            self.cursor = len(self.entries) - 1

    def page_up(self) -> None:
        self.move_up(10)

    def page_down(self) -> None:
        self.move_down(10)

    # -- selection -----------------------------------------------------------

    def toggle_select(self, index: int | None = None) -> None:
        target = self.cursor if index is None else index
        if target in self.selected:
            self.selected.discard(target)
        else:
            self.selected.add(target)
        self._selection_anchor = target

    def select_range(self, start: int, end: int) -> None:
        lo, hi = sorted((start, end))
        self.selected.update(range(lo, hi + 1))

    def select_all(self) -> None:
        self.selected = set(range(len(self.entries)))

    def clear_selection(self) -> None:
        self.selected.clear()

    def selected_entries(self) -> list[Entry]:
        return [self.entries[i] for i in sorted(self.selected)]

    def selection_or_cursor(self) -> list[Entry]:
        if self.selected:
            return self.selected_entries()
        entry = self.cursor_entry()
        return [entry] if entry else []

    # -- toggles -------------------------------------------------------------

    def toggle_hidden(self) -> None:
        self.settings.show_hidden = not self.settings.show_hidden
        self.reload()

    def cycle_sort(self) -> None:
        from ..core.sorting import SORT_MODES

        modes = list(SORT_MODES)
        current = self.settings.sort_mode
        next_index = (modes.index(current) + 1) % len(modes) if current in modes else 0
        self.settings.sort_mode = modes[next_index]
        self.reload()

    def set_filter(self, text: str) -> None:
        self.filter = text
        self.filter_substring = False
        self.reload()

    def set_filter_substring(self, text: str) -> None:
        """Filter by case-insensitive substring (type-ahead quick filter)."""
        self.filter = text
        self.filter_substring = bool(text)
        self.reload()

    def clear_filter(self) -> None:
        self.set_filter("")

    # -- introspection -------------------------------------------------------

    def count(self) -> int:
        return len(self.entries)

    def current_name(self) -> str:
        entry = self.cursor_entry()
        return entry.name if entry else ""
