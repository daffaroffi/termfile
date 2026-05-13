"""Change file ownership (uid/gid), POSIX only."""
from __future__ import annotations

import os
from pathlib import Path

from ..core.errors import OpError


def resolve_user(name_or_uid: str) -> int:
    """Resolve a username or numeric uid to a uid integer."""
    if name_or_uid.isdigit():
        return int(name_or_uid)
    try:
        import pwd

        return pwd.getpwnam(name_or_uid).pw_uid
    except (ImportError, KeyError) as exc:
        raise OpError(f"unknown user: {name_or_uid}") from exc


def resolve_group(name_or_gid: str) -> int:
    if name_or_gid.isdigit():
        return int(name_or_gid)
    try:
        import grp

        return grp.getgrnam(name_or_gid).gr_gid
    except (ImportError, KeyError) as exc:
        raise OpError(f"unknown group: {name_or_gid}") from exc


def chown_path(
    path: Path,
    user: str | None = None,
    group: str | None = None,
    recursive: bool = False,
) -> Path:
    """Change the owner and/or group of *path*."""
    path = Path(path)
    if user is None and group is None:
        raise OpError("chown requires a user or group")

    uid = resolve_user(user) if user else -1
    gid = resolve_group(group) if group else -1

    try:
        os.chown(path, uid, gid)
        if recursive and path.is_dir():
            for current, dirs, files in os.walk(path):
                for name in dirs + files:
                    os.chown(Path(current) / name, uid, gid)
    except (OSError, ValueError) as exc:
        raise OpError(f"chown failed: {exc}") from exc
    return path
