"""Clipboard-style buffers for copy/cut operations.

Keeps the selected paths plus an operation mode ('copy' or 'cut').
Pasting a copy duplicates entries; pasting a cut moves them (falling
back to a copy when the source no longer exists).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import SourceNotFound
from .copy import copy_path
from .move import move_path

log = logging.getLogger("termfile.buffers")

MODE_COPY = "copy"
MODE_CUT = "cut"


@dataclass
class Buffer:
    """Stateful copy/cut buffer shared by the TUI."""

    mode: str = MODE_COPY
    paths: list[Path] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not self.paths

    def set(self, paths: list[Path], mode: str) -> None:
        self.paths = [Path(p) for p in paths]
        self.mode = mode
        log.debug("buffer set: mode=%s count=%d", mode, len(self.paths))

    def clear(self) -> None:
        self.paths = []
        log.debug("buffer cleared")

    def describe(self) -> str:
        if self.is_empty():
            return "buffer kosong"
        label = "salin" if self.mode == MODE_COPY else "potong"
        return f"{label}: {len(self.paths)} item"

    def paste_into(self, dst_dir: Path, overwrite: bool = False) -> list[Path]:
        """Perform the paste; returns created paths.

        For cut buffers, missing sources are skipped instead of raising.
        """
        dst_dir = Path(dst_dir)
        dst_dir.mkdir(parents=True, exist_ok=True)
        created: list[Path] = []
        for src in self.paths:
            try:
                target = dst_dir / src.name
                if self.mode == MODE_COPY:
                    created.append(copy_path(src, target, overwrite=overwrite))
                else:
                    created.append(move_path(src, target, overwrite=overwrite))
            except SourceNotFound:
                log.warning("paste skipped missing source: %s", src)
                continue
        if self.mode == MODE_CUT:
            self.clear()
        return created
