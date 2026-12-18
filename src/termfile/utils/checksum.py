"""Checksum computation (md5, sha1, sha256) with progress hooks."""
from __future__ import annotations

import hashlib
from pathlib import Path

from ..core.errors import SourceNotFound

_ALGORITHMS = {
    "md5": hashlib.md5,
    "sha1": hashlib.sha1,
    "sha256": hashlib.sha256,
    "sha512": hashlib.sha512,
}

CHUNK_SIZE = 1024 * 256


def supported_algorithms() -> list[str]:
    return list(_ALGORITHMS)


def checksum_file(
    path: Path,
    algorithm: str = "sha256",
    on_progress=None,
) -> str:
    """Compute the hex digest of *path* with the given algorithm.

    *on_progress* is called with (bytes_read, total_bytes) as the file
    is streamed, letting a TUI render a progress bar.
    """
    if algorithm not in _ALGORITHMS:
        raise ValueError(f"unsupported algorithm: {algorithm}")
    path = Path(path)
    if not path.exists():
        raise SourceNotFound(f"no such file: {path}")
    if path.is_dir():
        raise SourceNotFound(f"is a directory: {path}")

    digest = _ALGORITHMS[algorithm]()
    total = path.stat().st_size
    read = 0
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
            read += len(chunk)
            if on_progress:
                on_progress(read, total)
    return digest.hexdigest()


def verify_checksum(path: Path, expected: str, algorithm: str = "sha256") -> bool:
    """True when the file's digest matches *expected* (hex)."""
    actual = checksum_file(path, algorithm)
    return actual.lower() == expected.lower()
