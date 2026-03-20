"""Unit tests for termfile.core.metadata."""
import os
import stat

from termfile.core.metadata import (
    ls_line,
    mode_string,
    octal_permissions,
    owner_group,
    size_bytes,
    type_char,
)


def test_mode_string_rwx():
    mode = stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR
    assert mode_string(mode) == "rwx------"


def test_mode_string_full():
    mode = (
        stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR
        | stat.S_IRGRP | stat.S_IXGRP
        | stat.S_IROTH | stat.S_IXOTH
    )
    assert mode_string(mode) == "rwxr-xr-x"


def test_type_char():
    assert type_char(stat.S_IFDIR) == "d"
    assert type_char(stat.S_IFLNK) == "l"
    assert type_char(stat.S_IFCHR) == "c"
    assert type_char(stat.S_IFREG) == "-"


def test_ls_line_combines():
    mode = stat.S_IFDIR | stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR
    assert ls_line(mode) == "drwx------"


def test_octal_permissions_synthetic_mode():
    assert octal_permissions(0o100755) == "755"
    assert octal_permissions(0o100600) == "600"
    assert octal_permissions(0o100777) == "777"


def test_size_bytes(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("12345")
    assert size_bytes(f) == 5


def test_size_bytes_missing(tmp_path):
    assert size_bytes(tmp_path / "nope") is None


def test_owner_group_returns_values(tmp_path):
    owner, group = owner_group(tmp_path)
    assert owner is not None
    assert group is not None
