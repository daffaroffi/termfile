"""Archive operations exposed through the ops API surface.

Wraps :mod:`termfile.utils.archives` so the command layer and TUI can
treat archives like any other file operation.
"""
from __future__ import annotations

from pathlib import Path

from ..utils.archives import extract_archive, make_archive


def archive_many(sources: list[Path], dest_path: Path, fmt: str | None = None) -> Path:
    """Create an archive of *sources*; format inferred from the extension."""
    if fmt is None:
        suffix = Path(dest_path).suffix.lstrip(".")
        fmt = {
            "zip": "zip",
            "gz": "gztar",
            "bz2": "bztar",
            "xz": "xztar",
            "tar": "tar",
        }.get(suffix, "zip")
    return make_archive(sources, Path(dest_path), fmt=fmt)


def extract_archive_to(archive: Path, dest_dir: Path) -> Path:
    """Extract *archive* into *dest_dir*."""
    return extract_archive(Path(archive), Path(dest_dir))
