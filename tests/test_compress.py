"""Tests for gzip compression helpers."""
import pytest

from termfile.utils.compress import (
    gunzip_bytes,
    gunzip_file,
    gzip_bytes,
    gzip_file,
)


def test_gzip_roundtrip(tmp_path):
    source = tmp_path / "app.log"
    source.write_bytes(b"line\n" * 1000)
    result = gzip_file(source)
    assert result.dest.name == "app.log.gz"
    assert result.dest.exists()
    assert result.final_size < result.original_size

    back = gunzip_file(result.dest)
    assert back.dest.read_bytes() == source.read_bytes()


def test_gzip_then_gunzip_removes_suffix(tmp_path):
    source = tmp_path / "data.txt"
    source.write_bytes(b"x" * 500)
    gz = gzip_file(source).dest
    result = gunzip_file(gz)
    assert result.dest.name == "data.txt"


def test_gzip_rejects_already_compressed(tmp_path):
    source = tmp_path / "a.txt"
    source.write_bytes(b"abc")
    gz = gzip_file(source).dest
    from termfile.core.errors import PathError

    with pytest.raises(PathError):
        gzip_file(gz)


def test_gunzip_rejects_plain_file(tmp_path):
    source = tmp_path / "plain.txt"
    source.write_text("not compressed")
    from termfile.core.errors import PathError

    with pytest.raises(PathError):
        gunzip_file(source)


def test_gzip_missing_file_raises(tmp_path):
    from termfile.core.errors import PathError

    with pytest.raises(PathError):
        gzip_file(tmp_path / "missing")


def test_byte_helpers_roundtrip():
    data = b"payload " * 100
    compressed = gzip_bytes(data)
    assert len(compressed) < len(data)
    assert gunzip_bytes(compressed) == data


def test_ratio_property(tmp_path):
    source = tmp_path / "noisy.log"
    source.write_bytes(b"0" * 10_000)
    result = gzip_file(source)
    assert result.ratio < 1.0
