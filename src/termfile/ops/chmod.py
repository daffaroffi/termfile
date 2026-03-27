"""Change file permissions (octal and symbolic modes)."""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from ..core.errors import OpError

_WHO = {"u": 0o4700, "g": 0o2070, "o": 0o1007, "a": 0o7777}
_PERM = {"r": 0o444, "w": 0o222, "x": 0o111, "s": 0o6000, "t": 0o1000}
_OPS = ("+", "-", "=")

_SYMBOLIC = re.compile(r"^([ugoa]*)([+\-=])([rwxst]*)$")


def parse_symbolic(spec: str) -> int:
    """Parse a symbolic mode like ``u+x`` or ``go-w`` into a mask.

    The returned integer encodes the additive and subtractive masks in
    the high/low halves: ``(add << 9) | sub``.
    """
    m = _SYMBOLIC.match(spec.strip())
    if not m:
        raise ValueError(f"invalid symbolic mode: {spec!r}")
    who, op, perms = m.groups()
    who_mask = 0
    for w in who or "a":
        who_mask |= _WHO[w]
    perm_mask = 0
    for p in perms:
        perm_mask |= _PERM[p]
    if op == "+":
        return (perm_mask & who_mask) << 9
    if op == "-":
        return perm_mask & who_mask
    # "=": clear then set
    clear = who_mask
    add = perm_mask & who_mask
    return (add << 9) | (clear << 18)


def apply_symbolic(current: int, spec: str) -> int:
    """Apply a symbolic spec to *current* mode, returning the new mode."""
    mask = parse_symbolic(spec)
    add = (mask >> 9) & 0o7777
    sub = mask & 0o7777
    clear = (mask >> 18) & 0o7777
    current &= ~clear
    current |= add
    current &= ~sub
    return current


def chmod_path(path: Path, mode_spec: str, recursive: bool = False) -> Path:
    """Change permissions of *path* using octal (``755``) or symbolic
    (``u+x``) syntax."""
    path = Path(path)
    try:
        if mode_spec.isdigit():
            mode = int(mode_spec, 8)
            os.chmod(path, mode)
            if recursive and path.is_dir():
                _chmod_tree(path, mode)
        else:
            current = stat.S_IMODE(path.stat().st_mode)
            mode = apply_symbolic(current, mode_spec)
            os.chmod(path, mode)
            if recursive and path.is_dir():
                _chmod_tree_symbolic(path, mode_spec)
    except (OSError, ValueError) as exc:
        raise OpError(f"chmod failed: {exc}") from exc
    return path


def _chmod_tree(root: Path, mode: int) -> None:
    for current, dirs, files in os.walk(root):
        os.chmod(Path(current), mode)
        for name in dirs + files:
            os.chmod(Path(current) / name, mode)


def _chmod_tree_symbolic(root: Path, spec: str) -> None:
    for current, dirs, files in os.walk(root):
        current_mode = stat.S_IMODE(os.stat(Path(current)).st_mode)
        os.chmod(Path(current), apply_symbolic(current_mode, spec))
        for name in dirs + files:
            p = Path(current) / name
            m = stat.S_IMODE(os.stat(p).st_mode)
            os.chmod(p, apply_symbolic(m, spec))
