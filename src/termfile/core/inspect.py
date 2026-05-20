"""One-shot inspection summary for a path (the 'stat' command)."""
from __future__ import annotations

from pathlib import Path

from ..utils.filetype import detect


def inspect_path(path: Path) -> dict:
    """Gather a human-friendly summary dict for *path*."""
    path = Path(path)
    from ..core.metadata import ls_line, octal_permissions, owner_group
    from ..utils.humanize import human_date, human_size

    info: dict = {
        "name": path.name,
        "path": str(path),
        "type": "directory" if path.is_dir() else "file",
    }
    try:
        st = path.stat()
        category, mime, label = detect(path.name)
        info.update(
            {
                "size": human_size(st.st_size),
                "size_bytes": st.st_size,
                "mime": mime,
                "kind": label,
                "mode": ls_line(st.st_mode),
                "octal": octal_permissions(st.st_mode),
                "modified": human_date(st.st_mtime),
                "links": st.st_nlink,
                "inode": st.st_ino,
            }
        )
        owner, group = owner_group(path)
        info["owner"] = owner
        info["group"] = group
        if path.is_dir():
            entries = sum(1 for _ in path.iterdir()) if path.is_dir() else 0
            info["entries"] = entries
    except OSError:
        pass
    return info


def render_inspect(info: dict) -> str:
    """Render an inspect dict into aligned lines."""
    lines = [f"{info.get('name', '?')}  ({info.get('kind', 'unknown')})", ""]
    for key in ("path", "type", "size", "mode", "octal", "owner", "group",
                "modified", "mime", "links", "inode", "entries"):
        value = info.get(key)
        if value is not None:
            lines.append(f"  {key:<10} {value}")
    return "\n".join(lines)
