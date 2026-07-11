"""Tests for empty directory discovery and pruning."""
from termfile.utils.emptydirs import find_empty_dirs, prune_empty_dirs


def test_finds_nested_empty_dirs(tmp_path):
    (tmp_path / "a" / "b").mkdir(parents=True)
    (tmp_path / "a" / "c").mkdir(parents=True)
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "keep.txt").write_text("x")
    empty = find_empty_dirs(tmp_path)
    names = {str(p.relative_to(tmp_path).as_posix()) for p in empty}
    assert "a" in names
    assert "a/b" in names
    assert "a/c" in names
    assert "full" not in names


def test_find_root_with_files_nowhere(tmp_path):
    (tmp_path / "deep").mkdir(parents=True)
    assert find_empty_dirs(tmp_path) == [tmp_path / "deep"]


def test_prune_dry_run_keeps_dirs(tmp_path):
    (tmp_path / "empty").mkdir()
    result = prune_empty_dirs(tmp_path, dry_run=True)
    assert (tmp_path / "empty").is_dir()
    assert result.removed == []


def test_prune_removes_bottom_up(tmp_path):
    (tmp_path / "a" / "b").mkdir(parents=True)
    result = prune_empty_dirs(tmp_path, dry_run=False)
    assert not (tmp_path / "a" / "b").exists()
    assert not (tmp_path / "a").exists()
    assert len(result.removed) == 2


def test_prune_keeps_dirs_with_files(tmp_path):
    (tmp_path / "keep").mkdir()
    (tmp_path / "keep" / "f.txt").write_text("x")
    prune_empty_dirs(tmp_path, dry_run=False)
    assert (tmp_path / "keep").exists()
