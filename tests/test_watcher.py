"""Tests for the polling directory watcher."""
import os
import time

import pytest

from termfile.utils.watcher import CREATED, MODIFIED, REMOVED, Watcher


def _make_tree(tmp_path):
    (tmp_path / "app.log").write_text("x")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "payload.bin").write_bytes(b"\x00\x01")
    return tmp_path


def test_first_poll_is_baseline(tmp_path):
    watcher = Watcher(_make_tree(tmp_path))
    assert watcher.poll() == []


def test_detects_created_file(tmp_path):
    watcher = Watcher(_make_tree(tmp_path))
    watcher.poll()
    (tmp_path / "new.txt").write_text("fresh")
    events = watcher.poll()
    assert any(e.kind == CREATED and e.path.name == "new.txt" for e in events)


def test_detects_modified_file(tmp_path):
    target = tmp_path / "app.log"
    watcher = Watcher(_make_tree(tmp_path))
    watcher.poll()
    time.sleep(0.02)
    target.write_text("changed content")
    events = watcher.poll()
    assert any(e.kind == MODIFIED and e.path == target for e in events)


def test_detects_removed_file(tmp_path):
    target = tmp_path / "app.log"
    watcher = Watcher(_make_tree(tmp_path))
    watcher.poll()
    target.unlink()
    events = watcher.poll()
    assert any(e.kind == REMOVED and e.path == target for e in events)


def test_ignores_hidden_files_by_default(tmp_path):
    root = _make_tree(tmp_path)
    (root / ".secret").write_text("x")
    watcher = Watcher(root)
    snapshot = watcher._scan()
    assert ".secret" not in snapshot


def test_include_hidden_when_enabled(tmp_path):
    root = _make_tree(tmp_path)
    (root / ".secret").write_text("x")
    watcher = Watcher(root, ignore_hidden=False)
    snapshot = watcher._scan()
    assert ".secret" in snapshot


def test_callback_receives_events(tmp_path):
    seen = []
    watcher = Watcher(_make_tree(tmp_path), on_event=seen.append)
    watcher.poll()
    (tmp_path / "note.txt").write_text("hi")
    watcher.poll()
    assert any(e.path.name == "note.txt" for e in seen)


def test_rejects_non_directory_root(tmp_path):
    f = tmp_path / "file.txt"
    f.write_text("x")
    with pytest.raises(Exception):
        Watcher(f)


def test_run_stops_after_iterations(tmp_path, monkeypatch):
    calls = []

    def fake_sleep(_):
        calls.append(1)

    monkeypatch.setattr("termfile.utils.watcher.time.sleep", fake_sleep)
    watcher = Watcher(_make_tree(tmp_path), interval=0)
    watcher.run(iterations=3)
    assert len(calls) == 3
