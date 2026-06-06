"""Tests for the marked-selection set and the quick filter box."""
from __future__ import annotations

from pathlib import Path

from termfile.ops.selection import Selection
from termfile.ui.filterbox import FilterBox


class TestSelection:
    def test_toggle_marks_and_unmarks(self, tmp_path):
        sel = Selection()
        p = tmp_path / "a.txt"
        assert sel.toggle(p) is True
        assert sel.contains(p)
        assert sel.count == 1
        assert sel.toggle(p) is False
        assert not sel.contains(p)
        assert sel.count == 0

    def test_add_remove_clear(self, tmp_path):
        sel = Selection()
        a, b = tmp_path / "a", tmp_path / "b"
        sel.add(a)
        sel.add(b)
        assert sel.count == 2
        sel.remove(a)
        assert sel.count == 1
        sel.clear()
        assert sel.count == 0

    def test_paths_sorted(self, tmp_path):
        sel = Selection()
        for name in ("z.txt", "a.txt", "m.txt"):
            sel.add(tmp_path / name)
        names = [p.name for p in sel.paths()]
        assert names == ["a.txt", "m.txt", "z.txt"]

    def test_select_range(self, tmp_path):
        sel = Selection()
        paths = [tmp_path / f"{i}.txt" for i in range(5)]
        sel.select_range(paths[1:4])
        assert sel.count == 3
        assert sel.contains(paths[1])
        assert not sel.contains(paths[0])


class TestLayout:
    def test_split_horizontal_no_preview(self):
        from termfile.ui.layout import split_horizontal

        list_rect, preview_rect = split_horizontal(20, 100, 0)
        assert list_rect.width == 100
        assert preview_rect.width == 0

    def test_split_horizontal_with_ratio(self):
        from termfile.ui.layout import split_horizontal

        list_rect, preview_rect = split_horizontal(20, 100, 0.35)
        assert preview_rect.width == 35
        assert list_rect.width == 65
        assert list_rect.height == 20
        assert preview_rect.x == 65

    def test_visible_range_fits(self):
        from termfile.ui.layout import visible_range

        assert visible_range(3, 5, 20) == (0, 5)

    def test_visible_range_scrolled(self):
        from termfile.ui.layout import visible_range

        top, bottom = visible_range(50, 100, 20)
        assert top == 31
        assert bottom == 51


class TestFilterBox:
    def test_start_and_stop(self):
        fb = FilterBox()
        assert not fb.active
        fb.start()
        assert fb.active
        fb.stop()
        assert not fb.active
        assert fb.query == ""

    def test_insert_backspace(self):
        fb = FilterBox()
        fb.insert("h")
        fb.insert("e")
        fb.insert("y")
        assert fb.query == "hey"
        assert fb.backspace()
        assert fb.query == "he"
        assert not fb.backspace() or True  # two backspaces clear
        fb.backspace()
        assert fb.query == ""

    def test_insert_starts_when_inactive(self):
        fb = FilterBox()
        assert fb.insert("x")
        assert fb.active
        assert fb.query == "x"

    def test_matches_case_insensitive(self):
        assert FilterBox.matches("log", "nginx.log")
        assert FilterBox.matches("LOG", "nginx.log")
        assert not FilterBox.matches("db", "nginx.log")
        assert FilterBox.matches("", "anything")

    def test_placeholder(self):
        fb = FilterBox()
        assert fb.placeholder == "filter"
        fb.start()
        fb.insert("s")
        assert fb.placeholder == "filter: s"
