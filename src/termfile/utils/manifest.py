"""Checksum manifests: create and verify SHA-256 manifests.

Generates a ``*.sha256`` style manifest file (one ``digest  path`` per
line, relative paths) and verifies a tree against an existing manifest.
Useful for deploy integrity checks and backup validation.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import TermfileError
from ..ops.atomic import atomic_write


@dataclass
class ManifestEntry:
    """One manifest line."""

    digest: str
    rel_path: str


@dataclass
class VerificationResult:
    """Outcome of verifying files against a manifest."""

    checked: int = 0
    ok: int = 0
    mismatched: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return self.ok == self.checked and not self.mismatched and not self.missing

    def summary(self) -> str:
        if self.valid:
            return f"all {self.checked} file(s) verified"
        problems = []
        if self.mismatched:
            problems.append(f"{len(self.mismatched)} mismatched")
        if self.missing:
            problems.append(f"{len(self.missing)} missing")
        return f"{self.ok}/{self.checked} ok, " + ", ".join(problems)


def _digest_of(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def create_manifest(root: Path, out: Path | None = None, *, skip_hidden: bool = True) -> Path:
    """Write a manifest covering every file under ``root``."""
    root = Path(root)
    if not root.is_dir():
        raise TermfileError(f"manifest root is not a directory: {root}")
    out = out or root / "MANIFEST.sha256"
    lines: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if skip_hidden and any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        digest = _digest_of(path)
        rel = path.relative_to(root).as_posix()
        lines.append(f"{digest}  {rel}")
    content = "\n".join(lines)
    if content:
        content += "\n"
    atomic_write(out, content.encode())
    return out


def _parse_manifest(manifest: Path) -> list[ManifestEntry]:
    entries: list[ManifestEntry] = []
    for raw in manifest.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split(None, 1)
        if len(parts) != 2:
            continue
        digest, rel = parts
        entries.append(ManifestEntry(digest=digest, rel_path=rel.lstrip("./")))
    return entries


def verify_manifest(root: Path, manifest: Path | None = None) -> VerificationResult:
    """Verify every entry in a manifest against the tree under ``root``."""
    root = Path(root)
    manifest = manifest or root / "MANIFEST.sha256"
    if not manifest.is_file():
        raise TermfileError(f"manifest not found: {manifest}")
    result = VerificationResult()
    for entry in _parse_manifest(manifest):
        target = root / entry.rel_path
        result.checked += 1
        if not target.is_file():
            result.missing.append(entry.rel_path)
            continue
        actual = _digest_of(target)
        if actual == entry.digest:
            result.ok += 1
        else:
            result.mismatched.append(entry.rel_path)
    return result


def verify_file(digest: str, path: Path) -> bool:
    """Compare a hex digest against the actual file content."""
    return _digest_of(Path(path)) == digest.lower()
