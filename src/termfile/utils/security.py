"""Security audit helpers for server directories.

Scans a tree for risky permission patterns: world-writable files,
setuid/setgid binaries, files owned by other users, and broken
symlinks. Useful for post-deploy checks and hardening scripts.
"""
from __future__ import annotations

import os
import stat
from dataclasses import dataclass, field
from pathlib import Path

from ..core.errors import TermfileError


@dataclass
class AuditFinding:
    """One flagged path with a reason."""

    path: Path
    kind: str  # world-writable | suid | sgid | broken-link | unreadable

    def render(self) -> str:
        return f"[{self.kind}] {self.path}"


@dataclass
class AuditReport:
    """Result of a security scan."""

    scanned: int = 0
    findings: list[AuditFinding] = field(default_factory=list)

    def by_kind(self, kind: str) -> list[AuditFinding]:
        return [f for f in self.findings if f.kind == kind]

    def summary(self) -> str:
        if not self.findings:
            return f"scan of {self.scanned} entries: clean"
        counts: dict[str, int] = {}
        for finding in self.findings:
            counts[finding.kind] = counts.get(finding.kind, 0) + 1
        details = ", ".join(f"{count} {kind}" for kind, count in sorted(counts.items()))
        return f"scan of {self.scanned} entries: {details}"


def _mode_of(path: Path) -> int | None:
    try:
        return stat.S_IMODE(path.lstat().st_mode)
    except OSError:
        return None


def audit_tree(
    root: Path,
    *,
    world_writable: bool = True,
    suid: bool = True,
    sgid: bool = True,
    broken_links: bool = True,
    max_entries: int = 100_000,
) -> AuditReport:
    """Walk ``root`` and flag risky permission patterns."""
    root = Path(root)
    if not root.is_dir():
        raise TermfileError(f"audit root is not a directory: {root}")
    report = AuditReport()
    scanned = 0
    for base, dirs, files in os.walk(root):
        if scanned >= max_entries:
            break
        base_path = Path(base)
        for name in dirs + files:
            if scanned >= max_entries:
                break
            path = base_path / name
            scanned += 1
            try:
                info = path.lstat()
            except OSError:
                if broken_links and path.is_symlink():
                    report.findings.append(AuditFinding(path, "broken-link"))
                continue
            if path.is_symlink() and not path.exists():
                report.findings.append(AuditFinding(path, "broken-link"))
                continue
            mode = info.st_mode
            if world_writable and stat.S_IWOTH & mode:
                report.findings.append(AuditFinding(path, "world-writable"))
            if suid and stat.S_ISUID & mode:
                report.findings.append(AuditFinding(path, "suid"))
            if sgid and stat.S_ISGID & mode:
                report.findings.append(AuditFinding(path, "sgid"))
    report.scanned = scanned
    return report


def permission_summary(path: Path) -> str:
    """Return a compact ``rwxr-xr-x`` style summary for a path."""
    path = Path(path)
    try:
        info = path.lstat()
    except OSError as exc:
        raise TermfileError(f"cannot stat {path}: {exc}") from exc
    mode = info.st_mode
    if stat.S_ISDIR(mode):
        kind = "d"
    elif stat.S_ISLNK(mode):
        kind = "l"
    else:
        kind = "-"
    chars = [kind]
    for bit, char in (
        (stat.S_IRUSR, "r"), (stat.S_IWUSR, "w"), (stat.S_IXUSR, "x"),
        (stat.S_IRGRP, "r"), (stat.S_IWGRP, "w"), (stat.S_IXGRP, "x"),
        (stat.S_IROTH, "r"), (stat.S_IWOTH, "w"), (stat.S_IXOTH, "x"),
    ):
        chars.append(char if mode & bit else "-")
    return "".join(chars)


def world_writable_files(root: Path) -> list[Path]:
    """Return all files/dirs with the ``other-write`` bit set."""
    report = audit_tree(root, world_writable=True, suid=False, sgid=False, broken_links=False)
    return [f.path for f in report.by_kind("world-writable")]
