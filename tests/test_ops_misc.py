"""Unit tests for rename, mkdir, chmod and buffers."""
import os
import stat

import pytest

from termfile.core.errors import DestinationExists, SourceNotFound
from termfile.ops.buffers import Buffer, MODE_COPY, MODE_CUT
from termfile.ops.chmod import apply_symbolic, chmod_path, parse_symbolic
from termfile.ops.mkdir import mkdir_nested, mkdir_path, touch_path
from termfile.ops.rename import rename_many, rename_path


def test_rename_path(tmp_path):
    f = tmp_path / "old.txt"
    f.write_text("x")
    renamed = rename_path(f, "new.txt")
    assert renamed.name == "new.txt"
    assert not f.exists()


def test_rename_rejects_bad_names(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("x")
    with pytest.raises(ValueError):
        rename_path(f, "..")
    with pytest.raises(ValueError):
        rename_path(f, "  ")


def test_rename_destination_exists_raises(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("1")
    (tmp_path / "b.txt").write_text("2")
    with pytest.raises(DestinationExists):
        rename_path(f, "b.txt")


def test_rename_auto_rename(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("1")
    (tmp_path / "b.txt").write_text("2")
    renamed = rename_path(f, "b.txt", auto_rename=True)
    assert renamed.name == "b (1).txt"


def test_rename_many_template(tmp_path):
    files = []
    for name in ("1.log", "2.log"):
        p = tmp_path / name
        p.write_text("x")
        files.append(p)
    results = rename_many(files, "backup-{n}.log")
    assert {p.name for p in results} == {"backup-01.log", "backup-02.log"}


def test_mkdir_path_recursive(tmp_path):
    created = mkdir_path(tmp_path / "a" / "b")
    assert created.is_dir()


def test_touch_path(tmp_path):
    f = touch_path(tmp_path / "empty.txt")
    assert f.exists()
    assert f.stat().st_size == 0


def test_mkdir_nested(tmp_path):
    target = mkdir_nested(tmp_path, "x/y/z")
    assert target.is_dir()


def test_parse_symbolic_plus():
    mask = parse_symbolic("u+x")
    assert (mask & 0o7777) == stat.S_IXUSR
    assert (mask >> 12) == 0  # no subtract field


def test_apply_symbolic_add_remove():
    assert apply_symbolic(0o644, "u+x") == 0o744
    assert apply_symbolic(0o666, "o-w") == 0o664
    assert apply_symbolic(0o644, "a+x") == 0o755
    assert apply_symbolic(0o644, "a-w") == 0o444
    assert apply_symbolic(0o644, "u=rw") == 0o644
    assert apply_symbolic(0o755, "go=") == 0o700


def test_chmod_octal(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("x")
    if os.name == "nt":
        pytest.skip("chmod semantics differ on Windows")
    chmod_path(f, "600")
    assert stat.S_IMODE(f.stat().st_mode) == 0o600


def test_chmod_invalid_spec(tmp_path):
    f = tmp_path / "f.txt"
    f.write_text("x")
    with pytest.raises(Exception):
        chmod_path(f, "bogus!")


def test_buffer_copy_paste(tmp_path):
    src = tmp_path / "s.txt"
    src.write_text("data")
    buf = Buffer()
    buf.set([src], MODE_COPY)
    assert buf.describe() != "buffer kosong"
    created = buf.paste_into(tmp_path / "out")
    assert (tmp_path / "out" / "s.txt").read_text() == "data"
    assert src.exists()  # copy keeps the source
    assert len(created) == 1
    assert not buf.is_empty()


def test_buffer_cut_paste_clears(tmp_path):
    src = tmp_path / "m.txt"
    src.write_text("data")
    buf = Buffer()
    buf.set([src], MODE_CUT)
    buf.paste_into(tmp_path / "out")
    assert not src.exists()
    assert buf.is_empty()  # cut clears the buffer


def test_buffer_skips_missing_sources(tmp_path):
    buf = Buffer()
    buf.set([tmp_path / "ghost.txt"], MODE_CUT)
    created = buf.paste_into(tmp_path / "out")
    assert created == []
    assert buf.is_empty()
