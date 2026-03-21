"""Unit tests for termfile.core.symlinks."""
import os

import pytest

from termfile.core.errors import PathError
from termfile.core.symlinks import (
    create_link,
    is_broken,
    is_symlink,
    link_chain,
    read_target,
    resolve,
)


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_create_and_read_symlink(tmp_path):
    target = tmp_path / "real.txt"
    target.write_text("x")
    link = create_link(str(target), tmp_path / "link.txt")
    assert is_symlink(link)
    assert read_target(link) == str(target)
    assert resolve(link) == target


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_broken_link_detected(tmp_path):
    link = create_link(str(tmp_path / "ghost"), tmp_path / "gone")
    assert is_broken(link)


def test_create_link_refuses_existing(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("x")
    with pytest.raises(PathError):
        create_link(str(f), f)


def test_is_symlink_false_for_plain_file(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("x")
    assert not is_symlink(f)


@pytest.mark.skipif(os.name == "nt", reason="symlinks need privileges on Windows")
def test_link_chain_follows_hops(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    c = tmp_path / "c"
    c.write_text("x")
    create_link("c", b)
    create_link("b", a)
    assert len(link_chain(a)) == 2
