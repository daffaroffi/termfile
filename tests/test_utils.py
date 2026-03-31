"""Unit tests for humanize, du, checksum and archives."""
import hashlib
import zipfile

import pytest

from termfile.utils.archives import extract_archive, make_archive
from termfile.utils.checksum import checksum_file, supported_algorithms, verify_checksum
from termfile.utils.du import du_many, du_path, du_per_directory
from termfile.utils.humanize import human_date, human_size, plural


def test_human_size():
    assert human_size(0) == "0 B"
    assert human_size(512) == "512 B"
    assert human_size(1024) == "1.0 KB"
    assert human_size(1536) == "1.5 KB"
    assert human_size(1024 ** 3) == "1.0 GB"
    assert human_size(None) == "?"
    assert human_size(1000, decimal=True) == "1.0 KB"


def test_human_date():
    import re

    assert re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", human_date(1000000000))


def test_plural():
    assert plural(1, "file") == "1 file"
    assert plural(3, "file") == "3 files"


def test_du_file(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("12345")
    assert du_path(f) == 5


def test_du_directory_recursive(tmp_path):
    (tmp_path / "a.txt").write_text("12345")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.txt").write_text("123456")
    assert du_path(tmp_path) == 11


def test_du_many_and_top(tmp_path):
    (tmp_path / "big.txt").write_text("x" * 100)
    (tmp_path / "small.txt").write_text("x")
    result = du_per_directory(tmp_path, top=1)
    assert result[0][0] == "big.txt"


def test_checksum_known_value(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("hello")
    expected = hashlib.sha256(b"hello").hexdigest()
    assert checksum_file(f) == expected
    assert checksum_file(f, "md5") == hashlib.md5(b"hello").hexdigest()


def test_checksum_progress_callback(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("hello world")
    calls = []
    checksum_file(f, on_progress=lambda r, t: calls.append((r, t)))
    assert calls and calls[-1][0] == calls[-1][1]


def test_checksum_supported_algorithms():
    assert set(supported_algorithms()) == {"md5", "sha1", "sha256", "sha512"}


def test_verify_checksum(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("abc")
    digest = checksum_file(f)
    assert verify_checksum(f, digest)
    assert not verify_checksum(f, "0" * 64)


def test_make_and_extract_zip(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "data.txt").write_text("payload")
    archive = make_archive([src], tmp_path / "bundle.zip", fmt="zip")
    assert archive.exists()
    assert zipfile.is_zipfile(archive)

    out = tmp_path / "out"
    extract_archive(archive, out)
    # the source folder name is preserved inside the archive
    assert (out / "src" / "data.txt").read_text() == "payload"


def test_make_tar_and_extract(tmp_path):
    src = tmp_path / "src.tar.gz"
    (tmp_path / "plain.txt").write_text("hello")
    archive = make_archive([tmp_path / "plain.txt"], src, fmt="gztar")
    assert archive.exists()
    out = tmp_path / "out2"
    extract_archive(archive, out)
    assert (out / "plain.txt").read_text() == "hello"


def test_unsupported_format_raises(tmp_path):
    with pytest.raises(Exception):
        make_archive([tmp_path], tmp_path / "x.rar", fmt="rar")


def test_extract_unknown_archive_raises(tmp_path):
    f = tmp_path / "mystery.bin"
    f.write_bytes(b"\x00\x01\x02")
    with pytest.raises(Exception):
        extract_archive(f, tmp_path / "out3")
