"""Unit tests for the command palette parser and executor."""
import pytest

from termfile.core.commands import (
    CommandContext,
    command_help_text,
    execute,
    parse_command,
)


def test_parse_simple_command():
    cmd = parse_command(":mkdir foo")
    assert cmd.name == "mkdir"
    assert cmd.args == ["foo"]


def test_parse_accepts_colon_optional():
    cmd = parse_command("cd /tmp")
    assert cmd.name == "cd"
    assert cmd.args == ["/tmp"]


def test_parse_handles_quotes():
    cmd = parse_command(':cp "my file.txt" "other file.txt"')
    assert cmd.args == ["my file.txt", "other file.txt"]


def test_parse_blank_and_comments_return_none():
    assert parse_command("") is None
    assert parse_command("   ") is None
    assert parse_command("# comment") is None


def test_parse_unknown_command_raises():
    with pytest.raises(ValueError):
        parse_command(":frobnicate x")


def test_parse_too_few_args_raises():
    with pytest.raises(ValueError):
        parse_command(":mkdir")


def test_parse_too_many_args_raises():
    with pytest.raises(ValueError):
        parse_command(":rename a b c")


def test_help_lists_all_commands():
    text = command_help_text()
    assert ":mkdir" in text
    assert ":cd" in text
    assert ":help" in text


def _make_ctx(tmp_path, **kwargs):
    messages = []
    return (
        CommandContext(
            cwd=tmp_path,
            notify=messages.append,
            error=messages.append,
            **kwargs,
        ),
        messages,
    )


def test_execute_mkdir(tmp_path):
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":mkdir newdir"), ctx)
    assert (tmp_path / "newdir").is_dir()
    assert any("created" in m for m in messages)


def test_execute_touch(tmp_path):
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":touch blank.txt"), ctx)
    assert (tmp_path / "blank.txt").exists()


def test_execute_cp_and_mv(tmp_path):
    (tmp_path / "a.txt").write_text("data")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":cp a.txt b.txt"), ctx)
    assert (tmp_path / "b.txt").exists()
    execute(parse_command(":mv b.txt c.txt"), ctx)
    assert not (tmp_path / "b.txt").exists()
    assert (tmp_path / "c.txt").exists()


def test_execute_rm_with_trash(tmp_path):
    (tmp_path / "victim.txt").write_text("x")
    trashed = []

    def fake_trash(path):
        trashed.append(path)
        return path

    ctx, _ = _make_ctx(tmp_path, use_trash=fake_trash)
    execute(parse_command(":rm victim.txt"), ctx)
    assert trashed  # used the trash path


def test_execute_sha256(tmp_path):
    (tmp_path / "f.txt").write_text("hello")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    digest = execute(parse_command(":sha256 f.txt"), ctx)
    assert len(digest) == 64
    assert any(digest in m for m in messages)


def test_execute_du(tmp_path):
    (tmp_path / "f.txt").write_text("12345")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    size = execute(parse_command(":du f.txt"), ctx)
    assert size == 5


def test_execute_cd_returns_path(tmp_path):
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":cd .."), ctx)
    assert result == tmp_path.parent


def test_execute_unknown_raises(tmp_path):
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    from termfile.core.commands import Command

    with pytest.raises(ValueError):
        execute(Command("bogus", [], ":bogus"), ctx)


def test_execute_text_commands(tmp_path):
    f = tmp_path / "notes.txt"
    f.write_text("one two\nthree four five\n")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)

    execute(parse_command(":wc notes.txt"), ctx)
    assert any("2 lines" in m for m in messages)

    execute(parse_command(":head notes.txt 1"), ctx)
    assert "one two" in messages

    execute(parse_command(":tail notes.txt 1"), ctx)
    assert "three four five" in messages

    execute(parse_command(":echo halo server"), ctx)
    assert "halo server" in messages


def test_execute_diff_command(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("x\ny")
    b.write_text("x\nz")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":diff a.txt b.txt"), ctx)
    assert any("z" in m for m in messages)


def test_execute_ls_command(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.log").write_text("x")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":ls"), ctx)
    assert "a.txt" in messages
    assert "b.log" in messages


def test_execute_cleanup_command_dry(tmp_path):
    import os
    import time

    old = tmp_path / "old.log"
    old.write_text("x")
    stamp = time.time() - 100 * 86400
    os.utime(old, (stamp, stamp))
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":cleanup 30"), ctx)
    assert len(result) == 1
    assert old.exists()  # dry run


def test_execute_dupes_command(tmp_path):
    (tmp_path / "a.txt").write_text("same data here")
    (tmp_path / "b.txt").write_text("same data here")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":dupes"), ctx)
    assert result.total_duplicates() == 1
    assert any("1 duplicates" in m for m in messages)


def test_execute_inspect_command(tmp_path):
    (tmp_path / "app.py").write_text("x = 1")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    info = execute(parse_command(":inspect app.py"), ctx)
    assert info["name"] == "app.py"


def test_execute_mirror_command(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    (src / "f.txt").write_text("payload")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":mirror src dst"), ctx)
    assert (dst / "f.txt").read_text() == "payload"
    assert len(result.copied) == 1


def test_execute_rotate_command(tmp_path):
    log = tmp_path / "app.log"
    log.write_text("x" * 5000)
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":rotate app.log 1000"), ctx)
    assert (tmp_path / "app.1.log").exists()


def test_execute_zip_and_extract(tmp_path):
    (tmp_path / "data.txt").write_text("payload")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":zip out.zip data.txt"), ctx)
    assert (tmp_path / "out.zip").exists()

    dest = tmp_path / "extracted"
    dest.mkdir()
    extract_ctx, _ = _make_ctx(dest, use_trash=lambda p: False)
    # forward slashes keep shlex from mangling Windows drive paths
    archive_arg = (tmp_path / "out.zip").as_posix()
    execute(parse_command(f":extract {archive_arg}"), extract_ctx)
    assert (dest / "data.txt").read_text() == "payload"


def test_execute_tree_command(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("x")
    (tmp_path / "readme.txt").write_text("x")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":tree"), ctx)
    assert any("docs" in m for m in messages)
    assert any("guide.md" in m for m in messages)


def test_execute_compare_command(tmp_path):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    (left / "same.txt").write_text("identical")
    (right / "same.txt").write_text("identical")
    (left / "only-left.txt").write_text("x")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":compare left right"), ctx)
    assert "only-left.txt" in result.only_left
    assert any("only-left.txt" in m for m in messages)


def test_execute_atomic_command(tmp_path):
    target = tmp_path / "conf.txt"
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":atomic conf.txt hello server"), ctx)
    assert target.read_text() == "hello server\n"


def test_execute_replace_command(tmp_path):
    (tmp_path / "app.conf").write_text("host = localhost")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":replace localhost db.internal *.conf"), ctx)
    assert result.files_changed == 1
    assert "db.internal" in (tmp_path / "app.conf").read_text()


def test_execute_eol_command(tmp_path):
    target = tmp_path / "win.txt"
    target.write_bytes(b"a\r\nb\r\n")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":eol win.txt lf"), ctx)
    assert target.read_bytes() == b"a\nb\n"


def test_execute_split_and_join_commands(tmp_path):
    source = tmp_path / "data.txt"
    source.write_text("\n".join(f"row {i}" for i in range(6)) + "\n")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    chunks = execute(parse_command(":split data.txt 3"), ctx)
    assert len(chunks) == 2
    ctx2, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    joined = execute(parse_command(":join merged.txt part001.txt part002.txt"), ctx2)
    assert (tmp_path / "merged.txt").exists()
    assert (tmp_path / "merged.txt").read_text() == source.read_text()


def test_execute_sort_command(tmp_path):
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":sort size"), ctx)
    assert result == "size"
    execute(parse_command(":sort"), ctx)
    assert any("sort modes" in m for m in messages)


def test_execute_audit_command(tmp_path):
    (tmp_path / "app.py").write_text("x")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    report = execute(parse_command(":audit"), ctx)
    assert report.scanned >= 1
    assert any("clean" in m or "entries" in m for m in messages)


def test_execute_perms_command(tmp_path):
    (tmp_path / "app.py").write_text("x")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    text = execute(parse_command(":perms app.py"), ctx)
    assert len(text) == 10  # kind char + 9 permission chars
    assert text[0] == "-"


def test_execute_backup_and_prune_commands(tmp_path):
    src = tmp_path / "data"
    src.mkdir()
    (src / "f.txt").write_text("payload")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":backup data backups"), ctx)
    assert result.archive.exists()
    ctx2, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    removed = execute(parse_command(":prune backups 0"), ctx2)
    assert len(removed) == 1


def test_execute_brename_command(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.txt").write_text("y")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    applied = execute(parse_command(":brename doc_{n}.txt *.txt"), ctx)
    assert len(applied) == 2
    assert (tmp_path / "doc_1.txt").exists()
    assert (tmp_path / "doc_2.txt").exists()


def test_execute_mtime_commands(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("x")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    info = execute(parse_command(":mtime f.txt 1000000000"), ctx)
    assert abs(info.mtime - 1000000000) < 2
    ctx2, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    age = execute(parse_command(":age f.txt"), ctx2)
    assert age > 700000000  # epoch 1e9 is far in the past


def test_execute_report_command(tmp_path):
    (tmp_path / "a.log").write_text("x" * 10)
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    report = execute(parse_command(":report"), ctx)
    assert report.total_files == 1
    assert any("Report for" in m for m in messages)
    ctx2, messages2 = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":report --json"), ctx2)
    assert any("total_files" in m for m in messages2)


def test_execute_emptydirs_command(tmp_path):
    (tmp_path / "empty").mkdir()
    (tmp_path / "full").mkdir()
    (tmp_path / "full" / "f.txt").write_text("x")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":emptydirs"), ctx)
    assert len(result.empty) == 1
    assert (tmp_path / "empty").is_dir()  # dry run keeps it
    ctx2, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":emptydirs --delete"), ctx2)
    assert not (tmp_path / "empty").exists()


def test_execute_df_command(tmp_path):
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    usage = execute(parse_command(":df"), ctx)
    assert usage.total > 0
    assert any("used" in m for m in messages)


def test_execute_top_command(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "big.bin").write_bytes(b"x" * 100)
    (tmp_path / "tiny").mkdir()
    (tmp_path / "tiny" / "small.bin").write_bytes(b"y")
    ctx, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    execute(parse_command(":top 2"), ctx)
    joined = "\n".join(messages)
    assert "data" in joined
    assert "tiny" in joined


def test_execute_gzip_commands(tmp_path):
    (tmp_path / "log.txt").write_bytes(b"x" * 2000)
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    gz = execute(parse_command(":gzip log.txt"), ctx)
    assert gz.exists()
    ctx2, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    plain = execute(parse_command(":gunzip log.txt.gz"), ctx2)
    assert plain.read_bytes() == b"x" * 2000


def test_execute_manifest_and_verify(tmp_path):
    (tmp_path / "app.txt").write_text("payload")
    ctx, _ = _make_ctx(tmp_path, use_trash=lambda p: False)
    manifest = execute(parse_command(":manifest"), ctx)
    assert manifest.exists()
    ctx2, messages = _make_ctx(tmp_path, use_trash=lambda p: False)
    result = execute(parse_command(":verify"), ctx2)
    assert result.valid
    assert any("verified" in m for m in messages)


def test_parse_expands_aliases():
    from termfile.core.commands import set_aliases

    set_aliases({"d": "ls", "q": "rm"})
    try:
        cmd = parse_command(":d")
        assert cmd.name == "ls"
        cmd = parse_command(":q notes.txt")
        assert cmd.name == "rm"
        assert cmd.args == ["notes.txt"]
    finally:
        set_aliases(None)


def test_parse_ignores_unknown_aliases():
    from termfile.core.commands import set_aliases

    set_aliases({"d": "ls"})
    try:
        with pytest.raises(ValueError):
            parse_command(":nope x")
    finally:
        set_aliases(None)
