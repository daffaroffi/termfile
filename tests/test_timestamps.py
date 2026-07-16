"""Tests for file timestamp operations."""
import time

import pytest

from termfile.ops.timestamps import (
    age_seconds,
    is_older_than,
    read_timestamps,
    set_mtime,
    set_mtime_from_reference,
)


def test_read_timestamps(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    info = read_timestamps(target)
    assert info.mtime > 0
    assert "modified" in info.render()


def test_set_mtime_to_past(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    past = time.time() - 5000
    set_mtime(target, past)
    info = read_timestamps(target)
    assert abs(info.mtime - past) < 2


def test_set_mtime_now(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    before = time.time()
    set_mtime(target)
    info = read_timestamps(target)
    assert before - 2 <= info.mtime <= time.time() + 2


def test_set_mtime_missing_raises(tmp_path):
    from termfile.core.errors import PathError

    with pytest.raises(PathError):
        set_mtime(tmp_path / "missing")


def test_copy_mtime_from_reference(tmp_path):
    ref = tmp_path / "ref.txt"
    target = tmp_path / "target.txt"
    ref.write_text("old")
    target.write_text("new")
    stamp = time.time() - 86400
    set_mtime(ref, stamp)
    set_mtime_from_reference(target, ref)
    assert abs(read_timestamps(target).mtime - stamp) < 2


def test_age_seconds(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    past = time.time() - 100
    set_mtime(target, past)
    assert abs(age_seconds(target) - 100) < 5


def test_is_older_than(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    past = time.time() - 100
    set_mtime(target, past)
    assert is_older_than(target, 50)
    assert not is_older_than(target, 500)
