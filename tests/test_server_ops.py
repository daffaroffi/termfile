"""Unit tests for chown, diff, cleanup and rotation."""
import os
import time

from termfile.utils.cleanup import CleanupOptions, prune_old_files, total_prunable_size
from termfile.utils.diff import diff_files, diff_texts, is_identical, similarity
from termfile.utils.rotating import rotate_log, truncate_log


def test_diff_texts_identical():
    assert diff_texts("a\nb", "a\nb") == ""


def test_diff_texts_changed():
    out = diff_texts("a\nb\nc", "a\nB\nc", "f1", "f2")
    assert "--- f1" in out
    assert "+++ f2" in out
    assert "-b" in out
    assert "+B" in out


def test_diff_files(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("line1\nline2")
    b.write_text("line1\nline2 changed")
    assert "line2 changed" in diff_files(a, b)


def test_is_identical(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("same")
    b.write_text("same")
    assert is_identical(a, b)
    b.write_text("different")
    assert not is_identical(a, b)


def test_similarity(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("hello world")
    b.write_text("hello world")
    assert similarity(a, b) == 1.0
    b.write_text("completely different content here")
    assert similarity(a, b) < 0.5


def test_prune_old_files_dry_run(tmp_path):
    old = tmp_path / "old.log"
    old.write_text("x")
    stamp = time.time() - 100 * 86400
    os.utime(old, (stamp, stamp))

    fresh = tmp_path / "fresh.log"
    fresh.write_text("x")

    result = prune_old_files(tmp_path, CleanupOptions(older_than_days=30))
    assert result == [old]
    assert old.exists()  # dry run by default


def test_prune_deletes_when_requested(tmp_path):
    old = tmp_path / "old.log"
    old.write_text("x")
    stamp = time.time() - 100 * 86400
    os.utime(old, (stamp, stamp))

    prune_old_files(tmp_path, CleanupOptions(older_than_days=30, dry_run=False))
    assert not old.exists()


def test_prune_pattern_and_keep_newest(tmp_path):
    for name in ("a.log", "b.log", "c.txt"):
        p = tmp_path / name
        p.write_text("x")
        stamp = time.time() - 100 * 86400
        os.utime(p, (stamp, stamp))
    result = prune_old_files(tmp_path, CleanupOptions(older_than_days=30, pattern="*.log"))
    assert {p.name for p in result} == {"a.log", "b.log"}
    assert "c.txt" not in [p.name for p in result]


def test_total_prunable_size(tmp_path):
    a = tmp_path / "a.log"
    b = tmp_path / "b.log"
    a.write_text("12345")
    b.write_text("123")
    assert total_prunable_size([a, b]) == 8


def test_rotate_log_skips_small(tmp_path):
    log = tmp_path / "app.log"
    log.write_text("small")
    result = rotate_log(log, max_size_bytes=1024 * 1024)
    assert result.rotated == []
    assert result.skipped == [log]


def test_rotate_log_rotates_big(tmp_path):
    log = tmp_path / "app.log"
    log.write_text("x" * 2000)
    result = rotate_log(log, max_size_bytes=1000, keep=3)
    assert len(result.rotated) == 1
    assert log.exists() is False
    rotated = result.rotated[0]
    assert rotated.name == "app.1.log"
    assert rotated.exists()
    assert rotated.read_text() == "x" * 2000


def test_rotate_log_shifts_generations(tmp_path):
    log = tmp_path / "app.log"
    log.write_text("y" * 2000)
    rotate_log(log, max_size_bytes=1000, keep=3)
    # second rotation creates the .1 file
    log.write_text("z" * 2000)
    result = rotate_log(log, max_size_bytes=1000, keep=3)
    assert len(result.rotated) == 1
    assert (tmp_path / "app.1.log").exists()


def test_truncate_log(tmp_path):
    log = tmp_path / "app.log"
    log.write_text("data data")
    freed = truncate_log(log)
    assert freed == 9
    assert log.stat().st_size == 0
