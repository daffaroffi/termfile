"""Scripted (non-interactive) command execution.

``run_script`` parses one command per line and executes each against a
fresh command context rooted at *cwd*. Used by ``termfile --exec`` so
the tool doubles as a small batch utility for server admin tasks.
"""
from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import Path

from ..config.loader import load_aliases
from ..ops.trash import trash_path
from .commands import CommandContext, execute, parse_command, set_aliases


@dataclass
class ScriptResult:
    """Outcome of a scripted run."""

    ok: bool = True
    lines: list[str] = field(default_factory=list)
    executed: int = 0
    failed: int = 0

    def render(self) -> str:
        return "\n".join(self.lines)


def run_script(
    script: str,
    cwd: str | Path,
    trash_enabled: bool = True,
    aliases: dict[str, str] | None = None,
) -> ScriptResult:
    """Execute a multi-line command script; returns a ScriptResult."""
    if aliases is not None:
        set_aliases(aliases)
    else:
        set_aliases(load_aliases().entries)
    result = ScriptResult()
    messages: list[str] = []

    ctx = CommandContext(
        cwd=Path(cwd),
        notify=messages.append,
        error=messages.append,
        trash_enabled=trash_enabled,
        use_trash=trash_path,
    )

    for raw_line in script.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            command = parse_command(line)
            if command is None:
                continue
            result.executed += 1
            outcome = execute(command, ctx)
            if outcome is not None and not isinstance(outcome, (Path, list, dict, int, str, bytes)):
                messages.append(str(outcome))
        except Exception as exc:  # noqa: BLE001
            result.failed += 1
            result.ok = False
            messages.append(f"error: {exc}")

    result.lines = messages
    return result


def split_lines(script: str) -> list[str]:
    """Split a script into logical lines, joining backslash continuations."""
    lines: list[str] = []
    parts: list[str] = []
    for raw in script.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.endswith("\\"):
            parts.append(line[:-1].strip())
            continue
        parts.append(line)
        lines.append(" ".join(parts))
        parts = []
    if parts:
        lines.append(" ".join(parts))
    return lines
