"""Unit tests for termfile.core.filters."""
from termfile.core.filters import (
    build_regex,
    compile_glob,
    filter_hidden,
    filter_pattern,
    is_hidden,
    matches_pattern,
)
from termfile.core.listing import Entry


def _entry(name):
    return Entry(name=name, path=None, kind="file", size=0, mtime=0.0,
                 is_dir=False, is_link=False)


def test_is_hidden():
    assert is_hidden(_entry(".config"))
    assert not is_hidden(_entry("config"))


def test_filter_hidden_drops_dotfiles():
    entries = [_entry("a"), _entry(".b"), _entry("c")]
    visible = filter_hidden(entries)
    assert [e.name for e in visible] == ["a", "c"]


def test_filter_hidden_keeps_when_requested():
    entries = [_entry("a"), _entry(".b")]
    assert len(filter_hidden(entries, show_hidden=True)) == 2


def test_matches_pattern_case_insensitive():
    assert matches_pattern(_entry("Server.LOG"), "*.log")
    assert matches_pattern(_entry("data.txt"), "data*")


def test_filter_pattern_empty_keeps_all():
    entries = [_entry("a"), _entry("b")]
    assert len(filter_pattern(entries, None)) == 2
    assert len(filter_pattern(entries, "")) == 2


def test_filter_pattern_glob():
    entries = [_entry("x.py"), _entry("x.md"), _entry("y.py")]
    result = filter_pattern(entries, "*.py")
    assert [e.name for e in result] == ["x.py", "y.py"]


def test_build_regex_escapes():
    rx = build_regex("a.b")
    assert rx.match("a.b")
    assert not rx.match("axb")  # the dot is literal


def test_compile_glob():
    matcher = compile_glob("*.txt")
    assert matcher("notes.TXT")
    assert not matcher("notes.md")
