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
