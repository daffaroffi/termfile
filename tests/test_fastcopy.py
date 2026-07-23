"""Tests for fast copy helpers."""
from termfile.ops.fastcopy import CopyStats, fast_copy


def test_fast_copy_streams_content(tmp_path):
    source = tmp_path / "big.bin"
    source.write_bytes(b"payload" * 1000)
    dest = tmp_path / "copy.bin"
    stats = fast_copy(source, dest)
    assert dest.read_bytes() == source.read_bytes()
    assert stats.bytes_copied == len(b"payload" * 1000)
    assert stats.method in ("reflink", "copy_file_range", "stream")


def test_fast_copy_reports_progress(tmp_path):
    source = tmp_path / "data.bin"
    source.write_bytes(b"x" * 500_000)
    dest = tmp_path / "out.bin"
    calls = []

    def progress(done, total):
        calls.append((done, total))

    fast_copy(source, dest, progress=progress)
    assert calls
    assert calls[-1][0] == calls[-1][1]  # finished at 100%


def test_fast_copy_missing_source_raises(tmp_path):
    from termfile.core.errors import PathError

    try:
        fast_copy(tmp_path / "nope", tmp_path / "out")
        raise AssertionError("expected PathError")
    except PathError:
        pass


def test_copy_stats_render():
    stats = CopyStats(bytes_copied=100, method="stream")
    assert "100" in stats.render()
    assert "stream" in stats.render()
