"""Edge cases for sorting: zero-byte files, empty lists and equal keys."""
from termfile.core.listing import Entry
from termfile.core.sorting import SORT_NAME, SORT_SIZE, sort_entries


def _entry(name, size=0, mtime=0.0, is_dir=False):
    return Entry(
        name=name,
        path=None,
        kind="dir" if is_dir else "file",
        size=size,
        mtime=mtime,
        is_dir=is_dir,
        is_link=False,
    )


def test_zero_byte_files_sort_last_by_size():
    entries = [_entry("empty", size=0), _entry("data", size=10), _entry("also-empty", size=0)]
    result = [e.name for e in sort_entries(entries, SORT_SIZE)]
    assert result[0] == "data"
    assert set(result[1:]) == {"empty", "also-empty"}


def test_directories_still_first_by_size():
    entries = [_entry("big", size=999), _entry("dir", size=0, is_dir=True)]
    assert [e.name for e in sort_entries(entries, SORT_SIZE)] == ["dir", "big"]


def test_equal_sizes_keep_input_order():
    entries = [_entry("b", size=10), _entry("a", size=10)]
    assert [e.name for e in sort_entries(entries, SORT_SIZE)] == ["b", "a"]


def test_empty_list_is_returned_as_is():
    assert sort_entries([], SORT_NAME) == []
    assert sort_entries([], SORT_SIZE) == []


def test_sorting_does_not_mutate_the_input_list():
    entries = [_entry("b"), _entry("a")]
    sort_entries(entries, SORT_NAME)
    assert [e.name for e in entries] == ["b", "a"]
