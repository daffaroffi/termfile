"""Batch rename plan builder.

Given a list of names and a rename expression (substitution or
numbering), produce a preview plan of ``old -> new`` pairs. The TUI
shows the plan for confirmation before any file is touched.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import TermfileError


@dataclass
class RenamePair:
    """One planned rename."""

    old: str
    new: str

    def render(self) -> str:
        marker = "ok" if self.new and self.new != self.old else "!?"
        return f"[{marker}] {self.old}  ->  {self.new}"


@dataclass
class RenamePlan:
    """A validated set of renames."""

    pairs: list[RenamePair] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.conflicts and all(p.new and p.new != p.old for p in self.pairs)

    def render(self) -> str:
        lines = [pair.render() for pair in self.pairs]
        for conflict in self.conflicts[:10]:
            lines.append(f"[!] {conflict}")
        return "\n".join(lines)


def _apply_pattern(name: str, pattern: str) -> str:
    """Handle ``{n}`` numbering and ``s/old/new/`` substitution."""
    if "s/" in pattern and pattern.count("/") >= 2:
        # s/old/new/ (optionally with g flag)
        body = pattern.strip()
        parts = body.split("/")
        flag = parts[-1] if parts[-1] in ("g", "i", "gi", "ig") else ""
        sep = parts[-2] if flag else parts[-1]
        if flag:
            old, new = parts[1], parts[2]
        else:
            old, new = parts[1], parts[2]
        count = 0 if "g" in flag else 1
        flags = re.IGNORECASE if "i" in flag else 0
        return re.sub(re.escape(old), new, name, count=count, flags=flags)
    return name


def build_plan(
    names: list[str],
    pattern: str,
    *,
    start: int = 1,
    prefix: str = "",
    suffix: str = "",
) -> RenamePlan:
    """Build a rename plan for ``names`` using a numbering scheme.

    ``pattern`` may be ``{n}`` (insert the counter), ``s/old/new/``
    (substitution) or ``name`` (add a prefix/suffix).
    """
    if not names:
        return RenamePlan()
    plan = RenamePlan()
    seen: set[str] = set()
    for index, name in enumerate(names, start=start):
        if "{n}" in pattern:
            new_name = pattern.replace("{n}", f"{index}")
        elif "s/" in pattern:
            new_name = _apply_pattern(name, pattern)
        else:
            new_name = pattern
        new_name = prefix + new_name + suffix
        if not new_name:
            plan.conflicts.append(f"{name}: empty new name")
            continue
        if new_name in seen and new_name != name:
            plan.conflicts.append(f"{name}: collides with {new_name}")
        seen.add(new_name)
        plan.pairs.append(RenamePair(old=name, new=new_name))
    return plan


def apply_plan(plan: RenamePlan, directory: Path) -> list[Path]:
    """Execute a validated plan inside ``directory``."""
    if not plan.valid:
        raise TermfileError("cannot apply an invalid rename plan")
    applied: list[Path] = []
    for pair in plan.pairs:
        old = directory / pair.old
        new = directory / pair.new
        if old.exists() and not new.exists():
            old.rename(new)
            applied.append(new)
    return applied
