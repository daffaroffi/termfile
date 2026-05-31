"""Detail column rendering (mode, size, date) for the entry list."""
from __future__ import annotations

from ..core.listing import Entry
from ..utils.humanize import human_date_short, human_size

#: column id -> (label, width)
COLUMNS: list[tuple[str, int]] = [
    ("mode", 11),
    ("size", 10),
    ("date", 16),
]


def render_columns(entry: Entry) -> dict[str, str]:
    """Return rendered values for each column id."""
    mode = ""
    if entry.is_dir:
        mode = "d"
    elif entry.is_link:
        mode = "l"
    else:
        mode = "-"
    try:
        import stat

        st = entry.path.lstat()
        mode += _perm_string(st.st_mode)
    except OSError:
        mode += "---------"

    size = "<dir>" if entry.is_dir else human_size(entry.size)
    date = human_date_short(entry.mtime)
    return {"mode": mode, "size": size, "date": date}


def _perm_string(mode: int) -> str:
    import stat as s

    chars = []
    for bit, char in (
        (s.S_IRUSR, "r"), (s.S_IWUSR, "w"), (s.S_IXUSR, "x"),
        (s.S_IRGRP, "r"), (s.S_IWGRP, "w"), (s.S_IXGRP, "x"),
        (s.S_IROTH, "r"), (s.S_IWOTH, "w"), (s.S_IXOTH, "x"),
    ):
        chars.append(char if mode & bit else "-")
    return "".join(chars)


def column_spec(enabled: list[str]) -> list[tuple[str, int]]:
    """Return the enabled column definitions in display order."""
    return [(cid, width) for cid, width in COLUMNS if cid in enabled]
