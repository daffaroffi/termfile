"""Kind-ordered type sorting: dirs, files, links and special files."""
from termfile.core.listing import (
    Entry,
    KIND_BLOCK,
    KIND_CHAR,
    KIND_DIR,
    KIND_FIFO,
    KIND_FILE,
    KIND_LINK,
    KIND_SOCKET,
)
from termfile.core.sorting import SORT_TYPE, sort_entries


def _entry(name, kind=KIND_FILE, is_dir=False):
    return Entry(
        name=name,
        path=None,
        kind=kind,
        size=0,
        mtime=0.0,
        is_dir=is_dir,
        is_link=kind == KIND_LINK,
    )


def test_type_sort_orders_kinds_and_names():
    entries = [
        _entry("socket", KIND_SOCKET),
        _entry("fifo", KIND_FIFO),
        _entry("link", KIND_LINK),
        _entry("b.txt", KIND_FILE),
        _entry("a.txt", KIND_FILE),
        _entry("dir", KIND_DIR, is_dir=True),
    ]
    result = [e.name for e in sort_entries(entries, SORT_TYPE)]
    assert result == ["dir", "a.txt", "b.txt", "link", "fifo", "socket"]


def test_unknown_kind_sorts_last():
    entries = [_entry("mystery", "weird"), _entry("dir", KIND_DIR, is_dir=True)]
    result = [e.name for e in sort_entries(entries, SORT_TYPE)]
    assert result == ["dir", "mystery"]


def test_block_and_char_files_keep_name_order():
    entries = [_entry("z", KIND_BLOCK), _entry("a", KIND_BLOCK), _entry("c", KIND_CHAR)]
    result = [e.name for e in sort_entries(entries, SORT_TYPE)]
    assert result == ["a", "z", "c"]
