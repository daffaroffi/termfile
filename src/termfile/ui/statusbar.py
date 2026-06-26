"""Status bar and header line rendering (pure string builders)."""
from __future__ import annotations

from ..utils.humanize import human_size, plural
from .model import FileListModel


def header_text(model: FileListModel, view_name: str) -> str:
    """Compose the top header line."""
    sort_label = model.settings.sort_mode.upper()
    filter_part = f" | filter: {model.filter}" if model.filter else ""
    return (
        f"[{view_name}] {model.cwd}"
        f"{filter_part} | {sort_label}"
    )


def selected_size_text(model: FileListModel) -> str:
    """Return a humanized total size of all selected entries."""
    entries = model.selected_entries()
    total = sum(e.sortable_size for e in entries if not e.is_dir)
    if total == 0 and not entries:
        return ""
    return human_size(total)


def status_text(
    model: FileListModel,
    buffer_desc: str,
    extra: str = "",
) -> str:
    """Compose the bottom status line."""
    count = model.count()
    selected = len(model.selected)
    hidden = "H" if model.settings.show_hidden else "."
    error = model.error or ""
    size_text = selected_size_text(model) if selected else ""
    parts = [
        f"{model.current_name() or '/'}",
        f"{count} item{'' if count == 1 else 's'}",
        f"{selected} selected ({size_text})" if selected else "",
        buffer_desc if buffer_desc else "",
        f"[{hidden}]",
        extra,
        error,
    ]
    return " | ".join(p for p in parts if p)


def prompt_prefix(mode: str) -> str:
    """Return the prompt prefix for an input mode."""
    return {
        "command": ":",
        "filter": "/",
        "rename": "rename > ",
        "mkdir": "mkdir > ",
        "find": "find > ",
        "confirm": "confirm (y/n) > ",
    }.get(mode, "> ")


def render_progress(done: int, total: int, width: int = 20) -> str:
    """Render a ``[####----] 50%`` progress bar."""
    if total <= 0:
        return "[--]"
    ratio = max(0.0, min(1.0, done / total))
    filled = int(ratio * width)
    bar = "#" * filled + "-" * (width - filled)
    return f"[{bar}] {int(ratio * 100)}%"


def render_size_stat(total_bytes: int, count: int) -> str:
    return f"{human_size(total_bytes)} in {plural(count, 'item')}"
