"""Tests for backup and restore helpers."""
from pathlib import Path

from termfile.utils.backup import (
    create_backup,
    list_backups,
    prune_backups,
    restore_backup,
    timestamped_name,
)


def test_create_and_restore_roundtrip(tmp_path):
    src = tmp_path / "data"
    src.mkdir()
    (src / "a.txt").write_text("alpha")
    (src / "sub").mkdir()
    (src / "sub" / "b.txt").write_text("beta")
    backups = tmp_path / "backups"
    result = create_backup(src, backups)
    assert result.archive.exists()
    assert result.entries == 3  # a.txt + sub dir + sub/b.txt

    restored = tmp_path / "restored"
    info = restore_backup(result.archive, restored)
    assert info.entries == 3
    assert (restored / "a.txt").read_text() == "alpha"
    assert (restored / "sub" / "b.txt").read_text() == "beta"


def test_backup_excludes_patterns(tmp_path):
    src = tmp_path / "data"
    src.mkdir()
    (src / "keep.txt").write_text("x")
    (src / "cache").mkdir()
    (src / "cache" / "tmp.bin").write_bytes(b"x")
    result = create_backup(src, tmp_path / "b", exclude=("cache",))
    assert result.entries == 1


def test_restore_missing_archive_raises(tmp_path):
    from termfile.core.errors import TermfileError

    try:
        restore_backup(tmp_path / "nope.tar.gz", tmp_path / "out")
        raise AssertionError("expected TermfileError")
    except TermfileError:
        pass


def test_list_backups_newest_first(tmp_path):
    (tmp_path / "backup-20240101-000000.tar.gz").write_bytes(b"x")
    (tmp_path / "backup-20240102-000000.tar.gz").write_bytes(b"x")
    backups = list_backups(tmp_path)
    assert len(backups) == 2
    assert "20240102" in backups[0].name


def test_list_backups_empty_dir(tmp_path):
    assert list_backups(tmp_path) == []


def test_prune_backups_keeps_newest(tmp_path):
    for day in ("01", "02", "03"):
        (tmp_path / f"backup-202401{day}-000000.tar.gz").write_bytes(b"x")
    removed = prune_backups(tmp_path, keep=2)
    assert len(removed) == 1
    assert "20240101" in removed[0].name
    assert len(list_backups(tmp_path)) == 2


def test_timestamped_name_format():
    name = timestamped_name(Path("/srv/app"))
    assert name.startswith("backup-")
    assert name.endswith(".tar.gz")
