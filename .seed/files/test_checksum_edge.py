"""Edge cases for the checksum helpers."""
import pytest

from termfile.core.errors import SourceNotFound
from termfile.utils.checksum import (
    checksum_file,
    supported_algorithms,
    verify_checksum,
)

EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_checksum_file_handles_empty_files(tmp_path):
    empty = tmp_path / "empty.bin"
    empty.write_bytes(b"")
    assert checksum_file(empty) == EMPTY_SHA256


def test_checksum_file_on_directory_is_clear(tmp_path):
    with pytest.raises(SourceNotFound) as excinfo:
        checksum_file(tmp_path)
    assert "is a directory" in str(excinfo.value)


def test_checksum_file_missing_path(tmp_path):
    with pytest.raises(SourceNotFound):
        checksum_file(tmp_path / "nope.bin")


def test_unsupported_algorithm_raises_value_error(tmp_path):
    target = tmp_path / "a.txt"
    target.write_text("x")
    with pytest.raises(ValueError):
        checksum_file(target, algorithm="crc32")


def test_verify_checksum_is_case_insensitive(tmp_path):
    target = tmp_path / "a.txt"
    target.write_text("hello")
    digest = checksum_file(target)
    assert verify_checksum(target, digest.upper()) is True
    assert verify_checksum(target, "0" * 64) is False


def test_supported_algorithms_cover_common_hashes():
    assert {"md5", "sha1", "sha256", "sha512"} <= set(supported_algorithms())
