"""Text preview of files (pure logic; rendering is done by the view)."""
from __future__ import annotations

from pathlib import Path

from ..utils.humanize import human_size

DEFAULT_MAX_BYTES = 64 * 1024
_MAX_PREVIEW_LINES = 1000


def preview_text(path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> list[str]:
    """Return up to *_MAX_PREVIEW_LINES* decoded lines from *path*.

    Returns [] for directories and binary files.
    """
    if path.is_dir():
        return []
    try:
        size = path.stat().st_size
        if size > max_bytes:
            return [f"[file too large: {human_size(size)}]"]
        data = path.read_bytes()[:max_bytes]
    except OSError:
        return ["[cannot read file]"]

    if b"\x00" in data[:1024]:
        return ["[binary file]"]
    try:
        text = data.decode("utf-8", errors="replace")
    except Exception:
        return ["[cannot decode file]"]
    lines = text.splitlines()
    if len(lines) > _MAX_PREVIEW_LINES:
        lines = lines[:_MAX_PREVIEW_LINES] + [f"... ({len(lines)} lines total)"]
    return lines


def preview_meta(path: Path) -> dict:
    """Gather lightweight metadata for the preview panel."""
    from ..core.metadata import ls_line, owner_group

    meta: dict = {"name": path.name}
    try:
        st = path.stat()
        meta["size"] = human_size(st.st_size)
        meta["mode"] = ls_line(st.st_mode)
        owner, group = owner_group(path)
        meta["owner"] = owner or "?"
        meta["group"] = group or "?"
        meta["mtime"] = st.st_mtime
    except OSError:
        pass
    return meta
