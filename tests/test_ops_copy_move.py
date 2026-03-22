"""Unit tests for copy and move operations."""
import pytest

from termfile.core.errors import DestinationExists, SourceNotFound
from termfile.ops.copy import copy_many, copy_path
from termfile.ops.move import move_many, move_path


def test_copy_file(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("hello")
    dst = copy_path(src, tmp_path / "b.txt")
    assert dst.read_text() == "hello"
    assert src.exists()


def test_copy_file_destination_exists_raises(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("1")
    dst = tmp_path / "b.txt"
    dst.write_text("2")
    with pytest.raises(DestinationExists):
        copy_path(src, dst)


def test_copy_with_auto_rename(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("1")
    dst = tmp_path / "b.txt"
    dst.write_text("2")
    created = copy_path(src, dst, auto_rename=True)
    assert created.name == "b (1).txt"


def test_copy_with_overwrite(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("new")
    dst = tmp_path / "b.txt"
    dst.write_text("old")
    copy_path(src, dst, overwrite=True)
    assert dst.read_text() == "new"


def test_copy_missing_source_raises(tmp_path):
    with pytest.raises(SourceNotFound):
        copy_path(tmp_path / "ghost.txt", tmp_path / "x.txt")


def test_copy_directory_recursive(tmp_path):
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "inner.txt").write_text("data")
    copy_path(src_dir, tmp_path / "dst")
    assert (tmp_path / "dst" / "inner.txt").read_text() == "data"


def test_copy_dir_into_itself_rejected(tmp_path):
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    with pytest.raises(ValueError):
        copy_path(src_dir, src_dir / "sub")


def test_copy_many(tmp_path):
    files = []
    for name in ("x.txt", "y.txt"):
        p = tmp_path / name
        p.write_text(name)
        files.append(p)
    created = copy_many(files, tmp_path / "out")
    assert len(created) == 2
    assert (tmp_path / "out" / "x.txt").exists()


def test_move_file(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("hello")
    dst = move_path(src, tmp_path / "b.txt")
    assert dst.read_text() == "hello"
    assert not src.exists()


def test_move_auto_rename(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("1")
    dst = tmp_path / "b.txt"
    dst.write_text("2")
    created = move_path(src, dst, auto_rename=True)
    assert created.name == "b (1).txt"
    assert not src.exists()


def test_move_many(tmp_path):
    srcs = []
    for name in ("m1.txt", "m2.txt"):
        p = tmp_path / name
        p.write_text("x")
        srcs.append(p)
    move_many(srcs, tmp_path / "dest")
    assert (tmp_path / "dest" / "m1.txt").exists()
    assert not (tmp_path / "m1.txt").exists()
