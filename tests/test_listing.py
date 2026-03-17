"""Unit tests for termfile.core.listing."""
from termfile.core.errors import PermissionDenied
from termfile.core.listing import KIND_DIR, KIND_FILE, classify, list_dir, walk


def test_list_dir_returns_entries(tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    (tmp_path / "sub").mkdir()
    entries = list_dir(tmp_path)
    names = {e.name for e in entries}
    assert "a.txt" in names
    assert "sub" in names


def test_list_dir_sorted(tmp_path):
    for name in ("b.txt", "a.txt", "c.txt"):
        (tmp_path / name).write_text("x")
    entries = list_dir(tmp_path)
    assert [e.name for e in entries] == ["a.txt", "b.txt", "c.txt"]


def test_dir_entry_flags(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "f.txt").write_text("data")
    by_name = {e.name: e for e in list_dir(tmp_path)}
    assert by_name["sub"].is_dir is True
    assert by_name["sub"].kind == KIND_DIR
    assert by_name["f.txt"].is_dir is False
    assert by_name["f.txt"].kind == KIND_FILE
    assert by_name["f.txt"].size == 4


def test_list_dir_missing_raises(tmp_path):
    import pytest

    from termfile.core.errors import TermfileError

    with pytest.raises(PermissionDenied):
        list_dir(tmp_path / "nope")


def test_list_dir_tolerates_bad_entries(tmp_path, monkeypatch):
    from termfile.core import listing as listing_module

    original = listing_module._entry_for

    def flaky(path):
        if path.name == "poison":
            raise OSError("stuck")
        return original(path)

    monkeypatch.setattr(listing_module, "_entry_for", flaky)
    (tmp_path / "poison").mkdir()
    (tmp_path / "ok.txt").write_text("x")
    entries = list_dir(tmp_path)
    assert any(e.name == "ok.txt" for e in entries)
    assert not any(e.name == "poison" for e in entries)


def test_walk_yields_all_paths(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "top.txt").write_text("1")
    (tmp_path / "sub" / "inner.txt").write_text("2")
    found = {p.relative_to(tmp_path).as_posix() for p in walk(tmp_path)}
    assert "top.txt" in found
    assert "sub" in found
    assert "sub/inner.txt" in found


def test_classify_directories(tmp_path):
    assert classify(tmp_path, is_dir=True, is_link=False) == KIND_DIR
    assert classify(tmp_path, is_dir=False, is_link=False) == KIND_FILE
