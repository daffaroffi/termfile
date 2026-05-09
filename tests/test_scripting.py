"""Unit tests for the scripted execution engine."""
from pathlib import Path

from termfile.core.scripting import run_script, split_lines
from termfile.ops.batch import BatchRename
from termfile.ops.linkops import hardlink_path, link_count


def test_run_script_mkdir_and_touch(tmp_path):
    script = "# comment\n:mkdir data\n:touch data/readme.txt\n"
    result = run_script(script, tmp_path)
    assert result.ok
    assert result.executed == 2
    assert (tmp_path / "data" / "readme.txt").exists()


def test_run_script_ignores_comments_and_blank(tmp_path):
    result = run_script("\n# nothing\n   \n", tmp_path)
    assert result.executed == 0
    assert result.ok


def test_run_script_reports_failure(tmp_path):
    result = run_script(":rm does-not-exist.txt\n", tmp_path)
    assert not result.ok
    assert result.failed == 1
    assert any("error" in line for line in result.lines)


def test_run_script_continues_after_error(tmp_path):
    script = ":mkdir okdir\n:boguscmd\n:mkdir another\n"
    result = run_script(script, tmp_path)
    assert result.failed == 1
    assert (tmp_path / "okdir").is_dir()
    assert (tmp_path / "another").is_dir()


def test_split_lines_handles_continuations():
    script = "mkdir a \\\n  b\nmkdir c"
    lines = split_lines(script)
    assert lines == ["mkdir a b", "mkdir c"]


def test_split_lines_simple():
    assert split_lines("a\nb\n\nc") == ["a", "b", "c"]


def test_batch_rename_plans(tmp_path):
    for name in ("file1.txt", "file2.txt", "other.log"):
        (tmp_path / name).write_text("x")
    batch = BatchRename()
    count = batch.plan(
        [tmp_path / "file1.txt", tmp_path / "file2.txt", tmp_path / "other.log"],
        r"^file",
        "doc",
    )
    assert count == 2
    assert ("file1.txt", "doc1.txt") in batch.dry_run()
    batch.apply()
    assert (tmp_path / "doc1.txt").exists()
    assert not (tmp_path / "file1.txt").exists()


def test_batch_rename_collisions(tmp_path):
    (tmp_path / "a.txt").write_text("1")
    (tmp_path / "b.txt").write_text("2")
    batch = BatchRename()
    batch.plan([tmp_path / "a.txt"], r"a", "b")  # would collide with b.txt
    assert batch.collisions()  # b.txt already exists


def test_batch_rename_no_match(tmp_path):
    (tmp_path / "x.txt").write_text("1")
    batch = BatchRename()
    assert batch.plan([tmp_path / "x.txt"], r"zzz", "y") == 0


def test_hardlink_creates_second_name(tmp_path):
    src = tmp_path / "orig.txt"
    src.write_text("data")
    dst = hardlink_path(src, tmp_path / "hard.txt")
    assert dst.exists()
    assert link_count(src) == 2
    assert src.read_text() == dst.read_text()


def test_hardlink_missing_source_raises(tmp_path):
    import pytest

    from termfile.core.errors import OpError

    with pytest.raises(OpError):
        hardlink_path(tmp_path / "ghost", tmp_path / "x")
