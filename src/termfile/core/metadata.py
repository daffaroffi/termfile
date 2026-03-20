"""Filesystem metadata helpers: permissions, ownership, sizes."""
from __future__ import annotations

import os
import stat as stat_module
from pathlib import Path

_PERM_BITS = [
    (stat_module.S_IRUSR, "r"),
    (stat_module.S_IWUSR, "w"),
    (stat_module.S_IXUSR, "x"),
    (stat_module.S_IRGRP, "r"),
    (stat_module.S_IWGRP, "w"),
    (stat_module.S_IXGRP, "x"),
    (stat_module.S_IROTH, "r"),
    (stat_module.S_IWOTH, "w"),
    (stat_module.S_IXOTH, "x"),
]


def mode_string(mode: int) -> str:
    """Render a stat mode as ``-rwxr-xr-x`` (ls -l style, no type char)."""
    out = []
    for bit, char in _PERM_BITS:
        out.append(char if mode & bit else "-")
    return "".join(out)


def type_char(mode: int) -> str:
    """Return the leading ls-style type character for *mode*."""
    if stat_module.S_ISDIR(mode):
        return "d"
    if stat_module.S_ISLNK(mode):
        return "l"
    if stat_module.S_ISBLK(mode):
        return "b"
    if stat_module.S_ISCHR(mode):
        return "c"
    if stat_module.S_ISFIFO(mode):
        return "p"
    if stat_module.S_ISSOCK(mode):
        return "s"
    return "-"


def ls_line(mode: int) -> str:
    """Full ``ls -l``-style permission column including the type char."""
    return type_char(mode) + mode_string(mode)


def octal_permissions(mode: int) -> str:
    """Render permission bits as ``755``-style octal."""
    return f"{stat_module.S_IMODE(mode):03o}"


def owner_group(path: Path) -> tuple[str | None, str | None]:
    """Return (owner, group) names; None values when unresolvable."""
    try:
        st = path.stat()
    except OSError:
        return None, None
    try:
        import grp
        import pwd
    except ImportError:  # non-POSIX platforms
        return str(st.st_uid), str(st.st_gid)
    try:
        owner = pwd.getpwuid(st.st_uid).pw_name
    except KeyError:
        owner = str(st.st_uid)
    try:
        group = grp.getgrgid(st.st_gid).gr_name
    except KeyError:
        group = str(st.st_gid)
    return owner, group


def size_bytes(path: Path) -> int | None:
    """File size in bytes, None when unreadable."""
    try:
        return path.stat().st_size
    except OSError:
        return None
