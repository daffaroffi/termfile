"""Unit tests for TUI state logic (no curses required)."""
from termfile.config.defaults import Settings
from termfile.ui.help import HELP_LINES
from termfile.ui.keymap import KeyMapper
from termfile.ui.model import FileListModel
from termfile.ui.preview import preview_text
from termfile.ui.prompt import Prompt
from termfile.ui.statusbar import header_text, render_progress, status_text


def _populated_model(tmp_path, settings=None):
    (tmp_path / "a.txt").write_text("aaa")
    (tmp_path / "b.txt").write_text("bbb")
    (tmp_path / ".hidden").write_text("h")
    sub = tmp_path / "subdir"
    sub.mkdir()
    (sub / "inner.txt").write_text("x")
    return FileListModel(tmp_path, settings)


def test_model_reload_sorted_dirs_first(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    assert model.entries[0].name == "subdir"
    assert {e.name for e in model.entries} == {"a.txt", "b.txt", "subdir"}


def test_model_hidden_toggle(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    assert not any(e.name == ".hidden" for e in model.entries)
    model.toggle_hidden()
    assert any(e.name == ".hidden" for e in model.entries)


def test_model_navigation(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    model.move_down()
    assert model.cursor_entry().name == "a.txt"
    model.move_down()
    model.move_down()
    assert model.cursor_entry().name == "b.txt"  # clamped at bottom
    model.move_top()
    assert model.cursor_entry().name == "subdir"


def test_model_selection(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    model.move_down()
    model.toggle_select()
    model.move_down()
    model.toggle_select()
    names = {e.name for e in model.selected_entries()}
    assert names == {"a.txt", "b.txt"}
    model.clear_selection()
    assert model.selected_entries() == []


def test_model_selection_or_cursor(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    # no selection -> cursor entry returned
    names = [e.name for e in model.selection_or_cursor()]
    assert names == ["subdir"]


def test_model_filter(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    model.set_filter("*.txt")
    names = {e.name for e in model.entries}
    assert names == {"a.txt", "b.txt"}
    model.clear_filter()
    assert model.count() == 3


def test_model_cycle_sort(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    assert model.settings.sort_mode == "name"
    model.cycle_sort()
    assert model.settings.sort_mode == "size"


def test_model_cd_follows_directory(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    model.cd(tmp_path / "subdir")
    assert model.cwd.name == "subdir"
    model.reload()
    assert model.entries[0].name == "inner.txt"


def test_model_cd_ignores_missing(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    model.cd(tmp_path / "nope")
    assert model.cwd == tmp_path


def test_model_reload_keeps_cursor_entry(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    model.move_down()
    model.move_down()
    assert model.current_name() == "b.txt"
    model.reload()  # external change; cursor should stay on b.txt
    assert model.current_name() == "b.txt"


def test_keymap_basic_bindings():
    km = KeyMapper()
    assert km.resolve("j") == "down"
    assert km.resolve("q") == "quit"
    assert km.resolve(":") == "command"


def test_keymap_custom_binding():
    settings = Settings()
    settings.key_down = "s"
    km = KeyMapper(settings)
    assert km.resolve("s") == "down"  # custom key works
    assert km.resolve("j") == "down"  # default alias still works
    assert km.resolve("q") == "quit"


def test_keymap_sequence_gg():
    km = KeyMapper()
    assert km.resolve("g") is None  # buffered, waiting for second key
    assert km.resolve("g") == "top"


def test_keymap_sequence_zz_quits():
    km = KeyMapper()
    assert km.resolve("z") is None
    assert km.resolve("z") == "quit"


def test_keymap_escape_cancels_pending():
    km = KeyMapper()
    km.resolve("g")
    assert km.resolve("escape") is None
    assert km.resolve("j") == "down"  # buffer cleared


def test_header_contains_cwd(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    text = header_text(model, "browse")
    assert str(tmp_path) in text
    assert "[browse]" in text


def test_status_shows_count_and_cursor(tmp_path):
    model = _populated_model(tmp_path)
    model.reload()
    text = status_text(model, "buffer kosong")
    assert "subdir" in text  # cursor name
    assert "3 items" in text
    assert "buffer kosong" in text


def test_status_shows_selected_size(tmp_path):
    from termfile.ui.statusbar import selected_size_text

    model = _populated_model(tmp_path)
    model.reload()
    assert selected_size_text(model) == ""  # nothing selected
    model.move_down()  # a.txt (3 bytes)
    model.toggle_select()
    model.move_down()  # b.txt (3 bytes)
    model.toggle_select()
    assert "6 B" in selected_size_text(model)
    text = status_text(model, "")
    assert "selected" in text
    assert "6 B" in text


def test_progress_bar():
    assert "50%" in render_progress(10, 20)
    assert render_progress(20, 20).startswith("[")
    assert render_progress(0, 0)  # no crash


def test_preview_text_file(tmp_path):
    f = tmp_path / "note.txt"
    f.write_text("line one\nline two\n")
    assert preview_text(f) == ["line one", "line two"]


def test_preview_binary(tmp_path):
    f = tmp_path / "bin.dat"
    f.write_bytes(b"\x00\x01\x02")
    assert preview_text(f) == ["[binary file]"]


def test_preview_large_file(tmp_path):
    f = tmp_path / "big.log"
    f.write_text("x" * 200_000)
    lines = preview_text(f, max_bytes=64 * 1024)
    assert lines and lines[0].startswith("[file too large")


def test_preview_directory_empty(tmp_path):
    assert preview_text(tmp_path) == []


def test_prompt_insert_and_edit():
    p = Prompt(mode="command")
    p.insert_text("mkdir foo")
    assert p.buffer == "mkdir foo"
    p.move_home()
    p.delete_before()  # nothing before cursor at home
    assert p.buffer == "mkdir foo"
    p.move_right()
    p.insert_char("x")
    assert p.buffer == "mxkdir foo"


def test_prompt_history():
    p = Prompt(mode="command")
    p.buffer = "cd /tmp"
    assert p.commit() == "cd /tmp"
    p.reset()
    p.buffer = "ls"
    p.commit()
    p.reset()
    p.history_back()
    assert p.buffer == "ls"
    p.history_back()
    assert p.buffer == "cd /tmp"


def test_prompt_empty_commit_returns_none():
    p = Prompt(mode="command")
    assert p.commit() is None


def test_help_mentions_key_actions():
    joined = "\n".join(HELP_LINES)
    assert ":command palette" in joined or "command palette" in joined
    assert "quit" in joined
