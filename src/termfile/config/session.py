"""Session persistence: remember open tabs and settings between runs."""
from __future__ import annotations

import json
import os
from pathlib import Path

from ..core.errors import ConfigError


def session_path() -> Path:
    base = os.environ.get("XDG_STATE_HOME")
    root = Path(base) / "termfile" if base else Path.home() / ".local" / "state" / "termfile"
    return root / "session.json"


class Session:
    """Serializable snapshot of a browsing session."""

    def __init__(self):
        self.cwd: str = os.getcwd()
        self.tabs: list[str] = []
        self.active_tab: int = 0
        self.sort_mode: str = "name"
        self.show_hidden: bool = False

    def to_dict(self) -> dict:
        return {
            "cwd": self.cwd,
            "tabs": self.tabs,
            "active_tab": self.active_tab,
            "sort_mode": self.sort_mode,
            "show_hidden": self.show_hidden,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        session = cls()
        session.cwd = data.get("cwd") or os.getcwd()
        session.tabs = [t for t in data.get("tabs", []) if isinstance(t, str)]
        session.active_tab = int(data.get("active_tab", 0))
        session.sort_mode = data.get("sort_mode", "name")
        session.show_hidden = bool(data.get("show_hidden", False))
        return session

    def save(self, path: Path | None = None) -> None:
        path = path or session_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        except OSError as exc:
            raise ConfigError(f"cannot save session: {exc}") from exc

    @classmethod
    def load(cls, path: Path | None = None) -> "Session":
        path = path or session_path()
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ConfigError(f"cannot load session: {exc}") from exc
        return cls.from_dict(data)

    def clear(self, path: Path | None = None) -> None:
        path = path or session_path()
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
