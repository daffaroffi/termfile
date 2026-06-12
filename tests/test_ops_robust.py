"""Tests for atomic writes, collision naming, and trash restore."""
from __future__ import annotations

import os

from termfile.core.errors import PathError
from termfile.ops.atomic import atomic_append, atomic_write
from termfile.ops.conflicts import split_name, unique_many, unique_name
from termfile.ops.trashrestore import FILES_DIR, INFO_DIR, TrashItem, list_trash, restore_item


class TestAtomicWrite:
    def test_writes_content(self, tmp_path):
        target = tmp_path / "data.txt"
        atomic_write(target, b"hello")
        assert target.read_bytes() == b"hello"

    def test_overwrites_existing(self, tmp_path):
        target = tmp_path / "data.txt"
        atomic_write(target, b"first")
        atomic_write(target, b"second")
        assert target.read_bytes() == b"second"

    def test_no_temp_left_behind(self, tmp_path):
        target = tmp_path / "data.txt"
        atomic_write(target, b"x")
        leftovers = [p for p in tmp_path.iterdir() if p != target]
        assert leftovers == []

    def test_missing_parent_raises(self, tmp_path):
        from termfile.ops.atomic import atomic_write as aw

        try:
            aw(tmp_path / "nope" / "f.txt", b"x")
            assert False, "should have raised"
        except PathError:
            pass

    def test_append_is_durable(self, tmp_path):
        target = tmp_path / "log.txt"
        atomic_append(target, b"a")
        atomic_append(target, b"b")
        assert target.read_bytes() == b"ab"


class TestUniqueName:
    def test_free_name_unchanged(self, tmp_path):
        assert unique_name(tmp_path / "a.txt") == tmp_path / "a.txt"

    def test_indexes_existing(self, tmp_path):
        (tmp_path / "a.txt").write_text("x")
        assert unique_name(tmp_path / "a.txt") == tmp_path / "a (1).txt"

    def test_increments_existing_index(self, tmp_path):
        (tmp_path / "a.txt").write_text("x")
        (tmp_path / "a (1).txt").write_text("x")
        assert unique_name(tmp_path / "a.txt") == tmp_path / "a (2).txt"

    def test_split_name(self):
        assert split_name("report.txt") == ("report", ".txt")
        assert split_name("noext") == ("noext", "")

    def test_unique_many_avoids_duplicates(self, tmp_path):
        (tmp_path / "a.txt").write_text("x")
        (tmp_path / "b.txt").write_text("x")
        names = ["a.txt", "a.txt", "b.txt"]
        result = unique_many(tmp_path, names)
        assert len({p.name for p in result}) == 3


class TestTrashRestore:
    def _make_trash(self, tmp_path, name="file.txt", content=b"data"):
        trash = tmp_path / "trash"
        (trash / FILES_DIR).mkdir(parents=True)
        (trash / INFO_DIR).mkdir(parents=True)
        (trash / FILES_DIR / name).write_bytes(content)
        (trash / INFO_DIR / f"{name}.trashinfo").write_text(
            f"Trash Info\nPath={tmp_path.as_posix()}/{name}\n"
            f"DeletionDate=2026-01-02T03:04:05\n"
        )
        return trash

    def test_list_trash(self, tmp_path):
        (tmp_path / "file.txt").write_text("data")
        trash = self._make_trash(tmp_path)
        items = list_trash(trash)
        assert len(items) == 1
        assert items[0].name == "file.txt"

    def test_restore_moves_back(self, tmp_path):
        # the original was deleted before trashing, so restore goes home
        trash = self._make_trash(tmp_path)
        item = list_trash(trash)[0]
        restored = restore_item(item)
        assert restored == tmp_path / "file.txt"
        assert (tmp_path / "file.txt").exists()
        assert not (trash / FILES_DIR / "file.txt").exists()

    def test_restore_collision_renames(self, tmp_path):
        (tmp_path / "file.txt").write_text("original")
        trash = self._make_trash(tmp_path)
        item = list_trash(trash)[0]
        restored = restore_item(item)
        assert restored.name == "file (1).txt"
        assert (tmp_path / "file.txt").read_text() == "original"

    def test_trash_item_missing_data(self, tmp_path):
        item = TrashItem(original=tmp_path / "x.txt", deleted_at=0.0, trash_file=tmp_path / "ghost.txt")
        try:
            restore_item(item)
            assert False
        except Exception:
            pass


class TestTreeAndCompare:
    def test_tree_renders_hierarchy(self, tmp_path):
        from termfile.utils.tree import build_tree

        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "inner.txt").write_text("x")
        (tmp_path / "top.txt").write_text("x")
        lines = build_tree(tmp_path)
        joined = "\n".join(lines)
        assert "sub" in joined
        assert "inner.txt" in joined
        assert "top.txt" in joined

    def test_compare_dirs(self, tmp_path):
        from termfile.core.dircmp import compare_dirs

        left = tmp_path / "left"
        right = tmp_path / "right"
        left.mkdir()
        right.mkdir()
        (left / "same.txt").write_text("x")
        (right / "same.txt").write_text("x")
        (left / "gone.txt").write_text("x")
        (right / "new.txt").write_text("x")
        (left / "diff.txt").write_text("aaaa")
        (right / "diff.txt").write_text("bbbbbb")
        result = compare_dirs(left, right)
        assert result.only_left == ["gone.txt"]
        assert result.only_right == ["new.txt"]
        assert "diff.txt" in result.changed
        assert "same.txt" not in result.changed
        assert result.identical == 1
        assert result.has_differences()
        assert "identical" in result.render()

    def test_compare_content_mode(self, tmp_path):
        from termfile.core.dircmp import compare_dirs

        left = tmp_path / "l"
        right = tmp_path / "r"
        left.mkdir()
        right.mkdir()
        (left / "same.txt").write_text("hello world")
        (right / "same.txt").write_text("hello world")
        result = compare_dirs(left, right, compare_content=True)
        assert result.identical == 1
        assert not result.has_differences()
