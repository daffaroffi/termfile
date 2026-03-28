"""Unit tests for delete and trash operations."""
import pytest

from termfile.core.errors import SourceNotFound
from termfile.ops.delete import delete_many, delete_path
from termfile.ops.trash import trash_path, trash_dir


def test_delete_file(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("x")
    assert delete_path(f) == 1
    assert not f.exists()


def test_delete_directory_counts_entries(tmp_path):
    d = tmp_path / "dir"
    d.mkdir()
    (d / "a.txt").write_text("1")
    sub = d / "sub"
    sub.mkdir()
    (sub / "b.txt").write_text("2")
    assert delete_path(d) == 4  # dir + a.txt + sub + b.txt
    assert not d.exists()


def test_delete_missing_raises(tmp_path):
    with pytest.raises(SourceNotFound):
        delete_path(tmp_path / "ghost")


def test_delete_many(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("1")
    b.write_text("2")
    assert delete_many([a, b]) == 2
    assert not a.exists() and not b.exists()


def test_trash_moves_and_writes_info(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    f = tmp_path / "keep.txt"
    f.write_text("valuable")
    trashed = trash_path(f)
    assert not f.exists()
    assert trashed.exists()
    assert trashed.read_text() == "valuable"
    info = tmp_path / "data" / "Trash" / "info" / "keep.txt.trashinfo"
    assert info.exists()
    assert "Path=" in info.read_text()


def test_trash_renames_on_collision(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    a = tmp_path / "same.txt"
    b = tmp_path / "same.txt"
    a.write_text("first")
    trash_path(a)
    b.write_text("second")
    second = trash_path(b)
    assert second.name == "same (1).txt"


def test_trash_dir_creates_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    root = trash_dir()
    assert root.exists()
