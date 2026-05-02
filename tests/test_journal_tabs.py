"""Unit tests for the undo journal and tab set."""
from pathlib import Path

from termfile.config.defaults import Settings
from termfile.ops.journal import (
    Journal,
    JournalEntry,
    KIND_CREATE,
    KIND_DELETE,
    KIND_MKDIR,
    KIND_MOVE,
    KIND_RENAME,
)
from termfile.ui.model import FileListModel
from termfile.ui.tabs import TabSet


def test_journal_record_and_peek():
    j = Journal()
    assert not j.can_undo()
    j.record(JournalEntry(KIND_MKDIR, Path("/tmp/foo")))
    assert j.can_undo()
    assert j.peek().describe().startswith("mkdir")


def test_journal_bounded():
    j = Journal(max_entries=3)
    for i in range(5):
        j.record(JournalEntry(KIND_MKDIR, Path(f"/tmp/d{i}")))
    assert len(j._entries) == 3
    assert j.peek().path.name == "d4"


def test_journal_undo_removes_created_file(tmp_path):
    f = tmp_path / "new.txt"
    f.write_text("x")
    j = Journal()
    j.record(JournalEntry(KIND_CREATE, f))
    j.undo_last()
    assert not f.exists()


def test_journal_undo_restores_moved_file(tmp_path):
    # record means: src was moved to dst
    src = tmp_path / "a.txt"
    dst = tmp_path / "b.txt"
    dst.write_text("data")
    j = Journal()
    j.record(JournalEntry(KIND_MOVE, src, extra=dst))
    j.undo_last()
    assert not dst.exists()
    assert src.exists()
    assert src.read_text() == "data"


def test_journal_undo_empty_returns_none():
    j = Journal()
    assert j.undo_last() is None


def test_journal_delete_not_auto_restored(tmp_path):
    f = tmp_path / "gone.txt"
    f.write_text("x")
    j = Journal()
    j.record(JournalEntry(KIND_DELETE, f))
    j.undo_last()  # logs a note, does not crash
    assert j.can_undo() is False


def test_journal_clear():
    j = Journal()
    j.record(JournalEntry(KIND_MKDIR, Path("/x")))
    j.clear()
    assert not j.can_undo()


def test_tabset_single_tab(tmp_path):
    model = FileListModel(tmp_path)
    tabs = TabSet(model)
    assert tabs.count() == 1
    assert tabs.current() is model


def test_tabset_add_and_switch(tmp_path):
    model = FileListModel(tmp_path)
    tabs = TabSet(model)
    sub = tmp_path / "sub"
    sub.mkdir()
    assert tabs.add_from(sub, Settings())
    assert tabs.count() == 2
    assert tabs.active == 1
    tabs.switch(0)
    assert tabs.active == 0
    tabs.next()
    assert tabs.active == 1
    tabs.previous()
    assert tabs.active == 0


def test_tabset_close_keeps_last(tmp_path):
    model = FileListModel(tmp_path)
    tabs = TabSet(model)
    assert not tabs.close()  # cannot close the last tab
    sub = tmp_path / "sub"
    sub.mkdir()
    tabs.add_from(sub, Settings())
    assert tabs.close()
    assert tabs.count() == 1


def test_tabset_max_tabs(tmp_path):
    model = FileListModel(tmp_path)
    tabs = TabSet(model)
    for i in range(10):
        d = tmp_path / f"d{i}"
        d.mkdir()
        added = tabs.add_from(d, Settings())
    # one initial + 8 more = 9 max
    assert tabs.count() == 9
