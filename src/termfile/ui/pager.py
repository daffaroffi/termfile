"""Internal text pager (less-like), pure scroll state."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Pager:
    """Scrollable text viewer state."""

    lines: list[str] = field(default_factory=list)
    top: int = 0
    title: str = ""

    def load(self, lines: list[str], title: str = "") -> None:
        self.lines = list(lines)
        self.title = title
        self.top = 0

    def height(self, view_height: int) -> int:
        return max(1, len(self.lines) - view_height)

    def scroll_down(self, view_height: int, amount: int = 1) -> None:
        self.top = min(self.height(view_height), self.top + amount)

    def scroll_up(self, amount: int = 1) -> None:
        self.top = max(0, self.top - amount)

    def page_down(self, view_height: int) -> None:
        self.scroll_down(view_height, max(1, view_height - 1))

    def page_up(self, view_height: int) -> None:
        self.scroll_up(max(1, view_height - 1))

    def go_home(self) -> None:
        self.top = 0

    def go_end(self, view_height: int) -> None:
        self.top = self.height(view_height)

    def visible(self, view_height: int) -> list[str]:
        return self.lines[self.top : self.top + view_height]

    def progress_pct(self, view_height: int) -> int:
        height = self.height(view_height)
        if height <= 0:
            return 100
        return int((self.top / height) * 100)

    def search(self, needle: str, start_from_top: bool = True) -> int | None:
        """Jump to the first line containing *needle*; returns its index."""
        low = needle.lower()
        for index, line in enumerate(self.lines):
            if low in line.lower():
                self.top = max(0, index - 1)
                return index
        return None
