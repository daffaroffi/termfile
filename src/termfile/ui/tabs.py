"""Multi-directory tabs for the file browser (pure state)."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..config.defaults import Settings
from .model import FileListModel

MAX_TABS = 9


@dataclass
class Tab:
    """A single tab: a model plus a label."""

    model: FileListModel
    label: str = field(default="")


class TabSet:
    """Ordered collection of tabs with an active index."""

    def __init__(self, initial_model: FileListModel):
        self.tabs: list[Tab] = [Tab(model=initial_model)]
        self.active = 0

    def current(self) -> FileListModel:
        return self.tabs[self.active].model

    def add(self, model: FileListModel, label: str = "") -> bool:
        if len(self.tabs) >= MAX_TABS:
            return False
        self.tabs.append(Tab(model=model, label=label))
        self.active = len(self.tabs) - 1
        return True

    def close(self, index: int | None = None) -> bool:
        if len(self.tabs) <= 1:
            return False
        target = self.active if index is None else index
        self.tabs.pop(target)
        if self.active >= len(self.tabs):
            self.active = len(self.tabs) - 1
        return True

    def switch(self, index: int) -> bool:
        if 0 <= index < len(self.tabs):
            self.active = index
            return True
        return False

    def next(self) -> None:
        self.active = (self.active + 1) % len(self.tabs)

    def previous(self) -> None:
        self.active = (self.active - 1) % len(self.tabs)

    def rename_active(self, label: str) -> None:
        self.tabs[self.active].label = label

    def count(self) -> int:
        return len(self.tabs)

    def labels(self) -> list[str]:
        return [t.label or t.model.cwd.name for t in self.tabs]

    def add_from(self, directory, settings: Settings) -> bool:
        from pathlib import Path

        directory = Path(directory)
        model = FileListModel(directory, settings)
        model.reload()
        return self.add(model, label=directory.name)
