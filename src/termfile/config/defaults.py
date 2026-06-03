"""Default application settings."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Settings:
    """Runtime settings with sane server-friendly defaults."""

    show_hidden: bool = False
    sort_mode: str = "name"
    color: bool = True
    confirm_delete: bool = True
    use_trash: bool = True
    preview_enabled: bool = True
    preview_max_bytes: int = 64 * 1024
    show_size: bool = True
    show_mtime: bool = True
    statusline_format: str = "{cwd} | {count} item | {buffer}"
    timestamp_format: str = "%Y-%m-%d %H:%M"
    detail_columns: bool = False
    preview_panel: bool = False
    preview_ratio: float = 0.35

    # Keys
    key_quit: str = "q"
    key_up: str = "k"
    key_down: str = "j"
    key_enter: str = "l"
    key_parent: str = "h"
    key_copy: str = "y"
    key_cut: str = "x"
    key_paste: str = "p"
    key_delete: str = "d"
    key_rename: str = "r"
    key_mkdir: str = "m"
    key_hidden: str = "."
    key_search: str = "/"
    key_command: str = ":"
    key_help: str = "?"
    key_select: str = " "
    key_sort: str = "S"
    key_quit_alt: str = "ZQ"

    def to_ini(self) -> str:
        lines = ["[general]"]
        for field in (
            "show_hidden", "sort_mode", "color", "confirm_delete", "use_trash",
            "preview_enabled", "preview_max_bytes", "show_size", "show_mtime",
            "statusline_format",
        ):
            lines.append(f"{field} = {getattr(self, field)}")
        return "\n".join(lines) + "\n"
