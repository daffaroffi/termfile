"""User-defined command aliases (``alias rm = trash`` style).

Aliases live in the config file under ``[aliases]`` and are expanded
before the command palette parser runs, letting admins define short
server-friendly shortcuts.
"""
from __future__ import annotations

import shlex
from dataclasses import dataclass, field


@dataclass
class Aliases:
    """Mapping of alias name -> replacement command."""

    entries: dict[str, str] = field(default_factory=dict)

    def add(self, name: str, command: str) -> None:
        self.entries[name.strip()] = command.strip()

    def expand(self, line: str) -> str:
        """Expand the first token if it is an alias; returns line unchanged otherwise."""
        line = line.strip()
        if not line:
            return line
        try:
            tokens = shlex.split(line)
        except ValueError:
            return line
        if not tokens or tokens[0] not in self.entries:
            return line
        replacement = self.entries[tokens[0]]
        rest = line[len(tokens[0]):]
        return (replacement + rest).strip()

    def from_ini_section(self, section) -> None:
        """Load alias lines from a configparser section."""
        if section is None:
            return
        for key, value in section.items():
            self.add(key, value)

    def to_ini(self) -> str:
        lines = ["[aliases]"]
        for name, command in sorted(self.entries.items()):
            lines.append(f"{name} = {command}")
        return "\n".join(lines) + "\n"
