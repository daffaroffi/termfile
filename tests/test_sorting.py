"""Unit tests for termfile.core.sorting."""
from termfile.core.listing import Entry
from termfile.core.sorting import (
    SORT_EXT,
    SORT_MTIME,
    SORT_NAME,
    SORT_SIZE,
    SORT_TYPE,
    sort_entries,
)


def _entry(name, size=10, mtime=1.0, is_dir=False, kind=None):
    return Entry(
        name=name,
        path=None,
        kind=kind or ("dir" if is_dir else "file"),
        size=size,
        mtime=mtime,
        is_dir=is_dir,
        is_link=False,
    )


def test_sort_by_name_dirs_first():
    entries = [
        _entry("b.txt"),
        _entry("a.txt"),
        _entry("zdir", is_dir=True),
    ]
    result = [e.name for e in sort_entries(entries, SORT_NAME)]
    assert result == ["zdir", "a.txt", "b.txt"]


def test_sort_by_size_desc():
    entries = [
        _entry("big", size=500),
        _entry("small", size=5),
        _entry("mid", size=50),
    ]
    result = [e.name for e in sort_entries(entries, SORT_SIZE)]
    assert result == ["big", "mid", "small"]


def test_sort_by_mtime_desc():
    entries = [
        _entry("old", mtime=1),
        _entry("new", mtime=3),
        _entry("mid", mtime=2),
    ]
    result = [e.name for e in sort_entries(entries, SORT_MTIME)]
    assert result == ["new", "mid", "old"]


def test_sort_by_extension_groups():
    entries = [
        _entry("readme.md"),
        _entry("a.py"),
        _entry("b.py"),
    ]
    result = [e.name for e in sort_entries(entries, SORT_EXT)]
    assert result.index("a.py") < result.index("b.py")
    assert result.index("b.py") < result.index("readme.md")


def test_sort_by_type_puts_dirs_first():
    entries = [
        _entry("file.txt"),
        _entry("dirx", is_dir=True),
    ]
    result = [e.name for e in sort_entries(entries, SORT_TYPE)]
    assert result == ["dirx", "file.txt"]


def test_unknown_mode_falls_back_to_name():
    entries = [_entry("b"), _entry("a")]
    result = [e.name for e in sort_entries(entries, "bogus")]
    assert result == ["a", "b"]
