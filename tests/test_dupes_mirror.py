"""Unit tests for duplicate finder, mirror and inspect."""
from termfile.core.inspect import inspect_path, render_inspect
from termfile.ops.find_dupes import find_duplicates
from termfile.ops.mirror import mirror_tree


def test_find_duplicates_detects_copies(tmp_path):
    (tmp_path / "a.txt").write_text("identical content")
    (tmp_path / "b.txt").write_text("identical content")
    (tmp_path / "c.txt").write_text("different content")

    result = find_duplicates(tmp_path)
    assert result.total_duplicates() == 1
    group = result.groups[0]
    assert len(group.paths) == 2
    assert {p.name for p in group.paths} == {"a.txt", "b.txt"}
    assert result.reclaimable_bytes() == len("identical content")


def test_find_duplicates_ignores_small_files(tmp_path):
    (tmp_path / "a.txt").write_text("ab")
    (tmp_path / "b.txt").write_text("ab")
    result = find_duplicates(tmp_path, min_size=100)
    assert result.groups == []


def test_find_duplicates_scans_count(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    result = find_duplicates(tmp_path)
    assert result.scanned == 1


def test_mirror_copies_missing(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    (src / "data.txt").write_text("hello")
    (src / "sub").mkdir()
    (src / "sub" / "inner.txt").write_text("inner")

    result = mirror_tree(src, dst)
    assert (dst / "data.txt").read_text() == "hello"
    assert (dst / "sub" / "inner.txt").read_text() == "inner"
    assert len(result.copied) == 2
    assert result.bytes_copied > 0


def test_mirror_skips_up_to_date(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    (src / "data.txt").write_text("same")

    mirror_tree(src, dst)
    result = mirror_tree(src, dst)
    assert result.copied == []
    assert len(result.skipped) == 1


def test_mirror_delete_extra(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    (src / "keep.txt").write_text("k")
    dst.mkdir()
    (dst / "keep.txt").write_text("k")
    (dst / "stale.txt").write_text("s")

    result = mirror_tree(src, dst, delete_extra=True)
    assert not (dst / "stale.txt").exists()
    assert "stale.txt" in [p.name for p in result.deleted]


def test_mirror_dry_run(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    (src / "data.txt").write_text("x")
    result = mirror_tree(src, dst, dry_run=True)
    assert not dst.exists()


def test_inspect_file(tmp_path):
    f = tmp_path / "app.py"
    f.write_text("print(1)")
    info = inspect_path(f)
    assert info["name"] == "app.py"
    assert info["mime"] == "text/x-python"
    assert "size" in info
    assert info["octal"].isdigit()


def test_inspect_directory(tmp_path):
    (tmp_path / "x.txt").write_text("x")
    info = inspect_path(tmp_path)
    assert info["type"] == "directory"
    assert info.get("entries") == 1


def test_render_inspect_contains_fields(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("x")
    text = render_inspect(inspect_path(f))
    assert "a.txt" in text
    assert "size" in text
    assert "mime" in text
