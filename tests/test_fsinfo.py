"""Tests for filesystem inspection helpers."""
import pytest

from termfile.utils.fsinfo import (
    DiskUsage,
    disk_usage,
    inode_usage,
    largest_subdirectories,
    mount_point,
)


def test_disk_usage_reports_numbers(tmp_path):
    usage = disk_usage(tmp_path)
    assert usage.total > 0
    assert usage.free >= 0
    assert usage.used >= 0
    assert 0.0 <= usage.percent_used <= 100.0
    assert "used" in usage.render()


def test_disk_usage_missing_path_raises(tmp_path):
    from termfile.core.errors import TermfileError

    with pytest.raises(TermfileError):
        disk_usage(tmp_path / "missing")


def test_inode_usage_may_be_none(tmp_path):
    result = inode_usage(tmp_path)
    if result is not None:
        assert result.total > 0
        assert "inodes" in result.render()


def test_largest_subdirectories(tmp_path):
    (tmp_path / "big").mkdir()
    (tmp_path / "small").mkdir()
    (tmp_path / "big" / "a.bin").write_bytes(b"x" * 5000)
    (tmp_path / "small" / "b.bin").write_bytes(b"y" * 10)
    top = largest_subdirectories(tmp_path)
    assert top[0][0] == "big"
    assert top[0][1] >= 5000


def test_largest_subdirectories_limit(tmp_path):
    for name in ("a", "b", "c"):
        (tmp_path / name).mkdir()
    top = largest_subdirectories(tmp_path, limit=2)
    assert len(top) == 2


def test_mount_point_returns_string(tmp_path):
    result = mount_point(tmp_path)
    assert isinstance(result, str)
    assert result


def test_mount_point_handles_missing(tmp_path):
    result = mount_point(tmp_path / "nowhere")
    assert isinstance(result, str)


def test_disk_usage_dataclass_render():
    usage = DiskUsage(total=100, used=25, free=75)
    assert usage.percent_used == 25.0
    assert "75" in usage.render()
