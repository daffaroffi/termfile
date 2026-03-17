"""Unit tests for termfile.core.paths."""
import os
from pathlib import Path

import pytest

from termfile.core.paths import (
    basename_of,
    expand,
    human_relative,
    is_relative_to,
    parent_of,
    same_file,
    sibling,
    split_leading,
    unique_name,
)


def test_expand_absolutizes(tmp_path):
    assert expand(tmp_path) == tmp_path


@pytest.mark.skipif(os.name == "nt", reason="tilde expansion uses USERPROFILE on Windows")
def test_expand_tilde(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert expand("~") == tmp_path
    assert expand("~/sub") == tmp_path / "sub"


def test_expand_environment_variables(tmp_path, monkeypatch):
    monkeypatch.setenv("TF_TEST_DIR", str(tmp_path))
    assert expand("$TF_TEST_DIR/child") == tmp_path / "child"


def test_parent_of(tmp_path):
    child = tmp_path / "a" / "b.txt"
    assert parent_of(child) == tmp_path / "a"


def test_basename_of(tmp_path):
    assert basename_of(tmp_path / "file.log") == "file.log"


def test_sibling(tmp_path):
    assert sibling(tmp_path / "a" / "b", "c") == tmp_path / "a" / "c"


def test_is_relative_to():
    base = Path("/var/log")
    assert is_relative_to(Path("/var/log/nginx"), base)
    assert is_relative_to(base, base)
    assert not is_relative_to(Path("/etc/passwd"), base)


def test_unique_name_untouched_when_free(tmp_path):
    p = tmp_path / "fresh.txt"
    assert unique_name(p) == p


def test_unique_name_increments(tmp_path):
    (tmp_path / "doc.txt").write_text("1")
    assert unique_name(tmp_path / "doc.txt") == tmp_path / "doc (1).txt"
    (tmp_path / "doc (1).txt").write_text("2")
    assert unique_name(tmp_path / "doc.txt") == tmp_path / "doc (2).txt"


def test_same_file_detects_same_inode(tmp_path):
    a = tmp_path / "x.txt"
    b = tmp_path / "y.txt"
    a.write_text("same")
    os.link(a, b)
    assert same_file(a, b)


def test_human_relative():
    base = Path("/srv/data")
    assert human_relative(Path("/srv/data"), base) == "."
    assert human_relative(Path("/srv/data/logs"), base) == "logs"
    assert human_relative(Path("/elsewhere"), base) == "/elsewhere"


def test_split_leading_absolute():
    # Root component is platform-dependent ('/' on POSIX, drive on Windows)
    parts = split_leading(Path("/a/b"))
    assert parts[-2:] == ["a", "b"]
    assert parts[0] in ("/", "\\", "C:\\")


def test_ensure_not_child_raises(tmp_path):
    from termfile.core.paths import ensure_not_child

    with pytest.raises(ValueError):
        ensure_not_child(tmp_path, tmp_path / "inner")
    # sibling is fine
    ensure_not_child(tmp_path, tmp_path.parent / "other")
