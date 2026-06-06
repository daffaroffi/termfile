"""Quick-filter input state (type-ahead filtering over entry names)."""
from __future__ import annotations


class FilterBox:
    """Small state machine for the type-ahead filter prompt.

    Characters typed here narrow the visible entry list in real time.
    The query is a case-insensitive substring match on the entry name.
    """

    def __init__(self) -> None:
        self.query: str = ""
        self.active: bool = False

    def start(self) -> None:
        self.active = True

    def stop(self) -> None:
        self.active = False
        self.query = ""

    def clear_query(self) -> None:
        self.query = ""

    def insert(self, char: str) -> bool:
        """Insert a single character; returns True when the query changed."""
        if not self.active:
            self.start()
        if char == "":
            return False
        self.query += char
        return True

    def backspace(self) -> bool:
        """Remove the last character; returns True when the query changed."""
        if not self.query:
            return False
        self.query = self.query[:-1]
        return True

    @property
    def placeholder(self) -> str:
        if not self.active:
            return "filter"
        return f"filter: {self.query}"

    @staticmethod
    def matches(query: str, name: str) -> bool:
        """Case-insensitive substring match used by the list filter."""
        if not query:
            return True
        return query.lower() in name.lower()
