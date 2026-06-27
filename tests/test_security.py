"""Tests for the security audit helpers."""
import os
import stat
import sys

import pytest

from termfile.utils.security import audit_tree, permission_summary, world_writable_files


SKIP_PERMS = pytest.mark.skipif(
    sys.platform.startswith("win"),
    reason="POSIX permission bits are not preserved on Windows",
)


@SKIP_PERMS
def test_clean_tree_has_no_findings(tmp_path):
    target = tmp_path / "safe.txt"
    target.write_text("x")
    os.chmod(target, 0o644)
    report = audit_tree(tmp_path)
    assert report.scanned >= 1
    assert report.findings == []


@SKIP_PERMS
def test_detects_world_writable(tmp_path):
    target = tmp_path / "open.txt"
    target.write_text("x")
    os.chmod(target, 0o666)
    report = audit_tree(tmp_path)
    kinds = {f.kind for f in report.findings}
    assert "world-writable" in kinds


@SKIP_PERMS
def test_detects_suid(tmp_path):
    target = tmp_path / "tool"
    target.write_text("#!/bin/sh\n")
    os.chmod(target, 0o4755)
    report = audit_tree(tmp_path)
    assert any(f.kind == "suid" for f in report.findings)


@SKIP_PERMS
def test_world_writable_helper(tmp_path):
    target = tmp_path / "open.txt"
    target.write_text("x")
    os.chmod(target, 0o666)
    hits = world_writable_files(tmp_path)
    assert target in hits


@SKIP_PERMS
def test_permission_summary(tmp_path):
    target = tmp_path / "script.sh"
    target.write_text("echo hi\n")
    os.chmod(target, 0o755)
    text = permission_summary(target)
    assert text.startswith("-rwxr-xr-x")


def test_permission_summary_directory(tmp_path):
    text = permission_summary(tmp_path)
    assert text.startswith("d")


def test_audit_missing_root_raises(tmp_path):
    from termfile.core.errors import TermfileError

    with pytest.raises(TermfileError):
        audit_tree(tmp_path / "missing")


def test_audit_respects_flags(tmp_path):
    target = tmp_path / "open.txt"
    target.write_text("x")
    os.chmod(target, 0o666)
    report = audit_tree(tmp_path, world_writable=False, suid=False, sgid=False)
    assert report.findings == []


@pytest.mark.skipif(sys.platform.startswith("win"), reason="symlinks need privileges on Windows")
def test_broken_symlink_detected(tmp_path):
    link = tmp_path / "dangling"
    link.symlink_to(tmp_path / "gone")
    report = audit_tree(tmp_path, broken_links=True)
    assert any(f.kind == "broken-link" for f in report.findings)
