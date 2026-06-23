"""Tests for bulk text operations."""
import pytest

from termfile.utils.textbulk import (
    join_files,
    normalize_line_endings,
    replace_in_files,
    split_file,
)


def test_replace_simple_across_files(tmp_path):
    (tmp_path / "a.conf").write_text("host = localhost\nport = 8080\n")
    (tmp_path / "b.conf").write_text("host = localhost\n")
    result = replace_in_files(tmp_path, "localhost", "db.internal", "*.conf")
    assert result.files_changed == 2
    assert result.total_replacements == 2
    assert "db.internal" in (tmp_path / "a.conf").read_text()


def test_replace_untouched_file_counts_as_processed(tmp_path):
    (tmp_path / "a.txt").write_text("keep me")
    result = replace_in_files(tmp_path, "nope", "x")
    assert result.files_processed == 1
    assert result.files_changed == 0


def test_replace_regex_mode(tmp_path):
    (tmp_path / "log.txt").write_text("ip 10.0.0.1 and ip 10.0.0.2\n")
    result = replace_in_files(tmp_path, r"ip \d+\.\d+\.\d+\.\d+", "ip REDACTED", regex=True)
    assert result.total_replacements == 2
    assert "REDACTED" in (tmp_path / "log.txt").read_text()


def test_replace_empty_needle_raises(tmp_path):
    with pytest.raises(ValueError):
        replace_in_files(tmp_path, "", "x")


def test_replace_skips_oversized_files(tmp_path):
    (tmp_path / "big.txt").write_text("needle " * 1000)
    result = replace_in_files(tmp_path, "needle", "x", max_bytes=64)
    assert result.files_processed == 0


def test_replace_missing_dir_raises(tmp_path):
    from termfile.core.errors import PathError

    with pytest.raises(PathError):
        replace_in_files(tmp_path / "missing", "a", "b")


def test_normalize_to_lf(tmp_path):
    target = tmp_path / "win.txt"
    target.write_bytes(b"one\r\ntwo\r\n")
    written = normalize_line_endings(target, "\n")
    assert written == len(b"one\ntwo\n")
    assert target.read_bytes() == b"one\ntwo\n"


def test_normalize_to_crlf(tmp_path):
    target = tmp_path / "unix.txt"
    target.write_bytes(b"one\ntwo\n")
    normalize_line_endings(target, "\r\n")
    assert target.read_bytes() == b"one\r\ntwo\r\n"


def test_normalize_invalid_newline_raises(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    with pytest.raises(ValueError):
        normalize_line_endings(target, "\r")


def test_split_file_into_chunks(tmp_path):
    source = tmp_path / "data.txt"
    source.write_text("\n".join(f"line {i}" for i in range(10)) + "\n")
    chunks = split_file(source, 4)
    assert len(chunks) == 3
    assert chunks[0].read_text().splitlines()[0] == "line 0"
    assert chunks[-1].read_text().splitlines()[0] == "line 8"


def test_join_files_concatenates(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("one\ntwo\n")
    b.write_text("three\n")
    dest = tmp_path / "joined.txt"
    lines = join_files([a, b], dest)
    assert lines == 3
    assert dest.read_text() == "one\ntwo\nthree\n"
