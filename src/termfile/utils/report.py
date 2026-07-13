"""Directory statistics reports.

Aggregate a tree into useful numbers for server reports: total size,
file count, per-extension breakdown, and the largest files. Emits plain
text, CSV, and JSON variants so it can feed dashboards or loggers.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import TermfileError
from ..utils.humanize import human_size


@dataclass
class ExtensionStat:
    """Size and count for a single extension bucket."""

    extension: str
    count: int = 0
    size: int = 0

    def render(self) -> str:
        return f"{self.extension or '(none)':<12} {self.count:>6}  {human_size(self.size)}"


@dataclass
class DirectoryReport:
    """Statistics for a scanned directory tree."""

    root: Path
    total_files: int = 0
    total_dirs: int = 0
    total_size: int = 0
    extensions: dict[str, ExtensionStat] = field(default_factory=dict)
    largest: list[tuple[str, int]] = field(default_factory=list)

    def top_extensions(self, limit: int = 10) -> list[ExtensionStat]:
        ordered = sorted(self.extensions.values(), key=lambda s: s.size, reverse=True)
        return ordered[:limit]

    def to_csv(self) -> str:
        lines = ["extension,count,size_bytes"]
        for stat in self.top_extensions(100):
            lines.append(f"{stat.extension},{stat.count},{stat.size}")
        return "\n".join(lines)

    def to_json(self) -> str:
        payload = {
            "root": str(self.root),
            "total_files": self.total_files,
            "total_dirs": self.total_dirs,
            "total_size": self.total_size,
            "largest": [{"path": p, "size": s} for p, s in self.largest[:10]],
            "extensions": {
                stat.extension: {"count": stat.count, "size": stat.size}
                for stat in self.top_extensions(100)
            },
        }
        return json.dumps(payload, indent=2)

    def render(self) -> str:
        lines = [
            f"Report for {self.root}",
            f"  {self.total_files} files, {self.total_dirs} dirs, {human_size(self.total_size)}",
            "",
            "Largest files:",
        ]
        for path, size in self.largest[:5]:
            lines.append(f"  {human_size(size):>10}  {path}")
        lines.append("")
        lines.append("Top extensions:")
        for stat in self.top_extensions(8):
            lines.append(f"  {stat.render()}")
        return "\n".join(lines)


def build_report(root: Path, *, max_entries: int = 200_000) -> DirectoryReport:
    """Scan a directory tree and aggregate statistics."""
    root = Path(root)
    if not root.is_dir():
        raise TermfileError(f"report root is not a directory: {root}")
    report = DirectoryReport(root=root)
    largest: list[tuple[str, int]] = []
    scanned = 0
    for base, dirs, files in os.walk(root):
        if scanned >= max_entries:
            break
        base_path = Path(base)
        report.total_dirs += len(dirs)
        for name in files:
            if scanned >= max_entries:
                break
            scanned += 1
            path = base_path / name
            try:
                size = path.stat().st_size
            except OSError:
                continue
            report.total_files += 1
            report.total_size += size
            ext = path.suffix.lstrip(".").lower()
            stat = report.extensions.setdefault(ext, ExtensionStat(extension=ext))
            stat.count += 1
            stat.size += size
            if len(largest) < 20:
                largest.append((str(path), size))
                largest.sort(key=lambda item: item[1], reverse=True)
            elif size > largest[-1][1]:
                largest[-1] = (str(path), size)
                largest.sort(key=lambda item: item[1], reverse=True)
    report.largest = largest
    return report
