"""Drive the Application with a fake curses screen (no terminal needed)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from termfile.config.defaults import Settings
from termfile.ui.app import Application
from termfile.ui.dialogs import ConfirmDialog


class FakeScreen:
    """Minimal duck-typed curses screen."""

    def __init__(self, height=24, width=80):
        self.h = height
        self.w = width
        self.keys = []
        self._key_index = 0
        self._subwins = []

    def getmaxyx(self):
        return (self.h, self.w)

    def getch(self):
        if self._key_index < len(self.keys):
            key = self.keys[self._key_index]
            self._key_index += 1
            return key
        return -1

    def keypad(self, enabled):
        pass

    def subwin(self, nlines, ncols, begin_y, begin_x):
        sub = FakeScreen(nlines, ncols)
        self._subwins.append(sub)
        return sub

    def erase(self):
        pass

    def addnstr(self, y, x, text, n, attr=None):
        pass

    def bkgd(self, char, attr=0):
        pass

    def move(self, y, x):
        pass

    def noutrefresh(self):
        pass

    def doupdate(self):
        pass


def make_app(tmp_path, settings=None):
    screen = FakeScreen()
    app = Application(screen, str(tmp_path), settings or Settings())
    app.model.reload()
    return app, screen


def test_application_initializes(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    app, _ = make_app(tmp_path)
    assert app.model.cwd == tmp_path
    assert app.model.count() == 1


def test_navigation_actions(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.txt").write_text("x")
    app, _ = make_app(tmp_path)
    assert app.model.current_name() == "a.txt"  # starts at top
    app.handle_action("down")
    assert app.model.current_name() == "b.txt"
    app.handle_action("bottom")
    assert app.model.current_name() == "b.txt"  # clamped
    app.handle_action("top")
    assert app.model.current_name() == "a.txt"


def test_quit_sets_running_false(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("quit")
    assert app.running is False


def test_parent_navigation(tmp_path):
    sub = tmp_path / "sub"
    sub.mkdir()
    app, _ = make_app(tmp_path)
    app.model.move_down()  # subdir (dirs first)
    app.handle_action("enter")
    assert app.model.cwd == sub
    app.handle_action("parent")
    assert app.model.cwd == tmp_path


def test_copy_cut_paste_flow(tmp_path):
    (tmp_path / "a.txt").write_text("data")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("copy")
    assert not app.clipboard.is_empty()
    sub = tmp_path / "dest"
    sub.mkdir()
    app.model.cd(sub)
    app.model.reload()
    app.handle_action("paste")
    assert (sub / "a.txt").read_text() == "data"


def test_delete_requires_confirmation(tmp_path):
    (tmp_path / "victim.txt").write_text("x")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("delete")
    assert app.input_mode == "confirm"
    # refuse -> file stays
    app._dispatch("n")
    assert (tmp_path / "victim.txt").exists()

    app.model.move_down()
    app.handle_action("delete")
    app._dispatch("y")
    assert not (tmp_path / "victim.txt").exists()


def test_mkdir_prompt(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("mkdir")
    assert app.input_mode == "mkdir"
    app._feed_prompt("newdir")
    app._feed_prompt("enter")
    assert (tmp_path / "newdir").is_dir()
    assert app.input_mode is None


def test_filter_prompt(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.log").write_text("x")
    app, _ = make_app(tmp_path)
    app.handle_action("filter")
    app._feed_prompt("*.txt")
    app._feed_prompt("enter")
    assert app.model.count() == 1
    assert app.model.entries[0].name == "a.txt"


def test_command_palette_mkdir(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("command")
    app._feed_prompt("mkdir made")
    app._feed_prompt("enter")
    assert (tmp_path / "made").is_dir()


def test_command_palette_error_sets_error_message(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("command")
    app._feed_prompt("boguscmd x")
    app._feed_prompt("enter")
    assert app.error_message


def test_hidden_toggle_action(tmp_path):
    (tmp_path / ".secret").write_text("x")
    app, _ = make_app(tmp_path)
    assert app.model.count() == 0
    app.handle_action("toggle_hidden")
    assert app.model.count() == 1


def test_bookmark_add(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("bookmark_add")
    assert app.bookmarks.contains(str(tmp_path))


def test_help_view_toggle(tmp_path):
    app, _ = make_app(tmp_path)
    assert app.view == "browse"
    app.handle_action("help")
    assert app.view == "help"
    app.handle_action("help")
    assert app.view == "browse"


def test_escape_cancels_prompt(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("command")
    assert app.input_mode == "command"
    app._dispatch("escape")
    assert app.input_mode is None


def test_zip_selection(tmp_path):
    (tmp_path / "a.txt").write_text("data")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("zip")
    assert any(p.name.endswith(".zip") for p in tmp_path.iterdir())


def test_extract_cursor(tmp_path):
    (tmp_path / "a.txt").write_text("data")
    import zipfile

    with zipfile.ZipFile(tmp_path / "bundle.zip", "w") as zf:
        zf.write(tmp_path / "a.txt", "a.txt")

    sub = tmp_path / "sub"
    sub.mkdir()
    app, _ = make_app(sub)
    # point cursor at the zip by listing tmp_path instead
    app2, _ = make_app(tmp_path)
    app2.model.set_filter("bundle.zip")
    app2.handle_action("extract")
    assert (tmp_path / "a.txt").exists()


def test_confirm_dialog():
    d = ConfirmDialog(question="hapus?", default=False)
    assert d.feed("n") is False
    assert d.answered

    d.reset("hapus?", default=True)
    assert d.feed("enter") is True

    d.reset("hapus?")
    assert d.feed("garbage") is None
    assert d.feed("Y") is True


def test_prompt_history_navigation(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("command")
    app._feed_prompt("mkdir one")
    app._feed_prompt("enter")
    app.handle_action("command")
    app._feed_prompt("up")  # history back
    assert app.prompt.buffer == "mkdir one"


def test_pager_opens_for_text_file(tmp_path):
    (tmp_path / "readme.txt").write_text("line1\nline2\nline3\n")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("view")
    assert app.view == "pager"
    assert app.pager.lines == ["line1", "line2", "line3"]


def test_pager_closes_with_q(tmp_path):
    (tmp_path / "readme.txt").write_text("x")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("view")
    app._dispatch_pager("q")
    assert app.view == "browse"


def test_pager_scrolls(tmp_path):
    (tmp_path / "big.txt").write_text("\n".join(f"line{i}" for i in range(50)))
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("view")
    app._dispatch_pager("j")
    assert app.pager.top == 1
    app._dispatch_pager("G")
    assert app.pager.top > 1


def test_pager_skips_binary(tmp_path):
    (tmp_path / "blob.bin").write_bytes(b"\x00\x01\x02")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("view")
    assert app.view == "browse"  # not previewable


def test_undo_removes_created_file(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("mkdir")
    app._feed_prompt("dirx")
    app._feed_prompt("enter")
    assert (tmp_path / "dirx").is_dir()
    app.handle_action("undo")
    assert not (tmp_path / "dirx").exists()


def test_undo_empty_returns_message(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("undo")
    assert app.message == "nothing to undo"


def test_tab_new_and_switch(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("tab_new")
    assert app.tabs.count() == 2
    assert app.tabs.active == 1
    app.handle_action("tab_prev")
    assert app.tabs.active == 0
    app.handle_action("tab_next")
    assert app.tabs.active == 1


def test_tab_close_keeps_one(tmp_path):
    app, _ = make_app(tmp_path)
    app.handle_action("tab_new")
    app.handle_action("tab_new")
    assert app.tabs.count() == 3
    app.handle_action("tab_close")
    assert app.tabs.count() == 2


def test_session_save_and_restore(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    from termfile.config.session import Session

    session = Session()
    session.cwd = str(tmp_path)
    session.tabs = [str(tmp_path)]
    session.sort_mode = "size"
    session.show_hidden = True
    session.save()

    loaded = Session.load()
    assert loaded.cwd == str(tmp_path)
    assert loaded.sort_mode == "size"
    assert loaded.show_hidden is True


def test_application_from_session(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    from termfile.config.session import Session

    sub = tmp_path / "sub"
    sub.mkdir()
    session = Session()
    session.cwd = str(tmp_path)
    session.tabs = [str(tmp_path), str(sub)]
    session.active_tab = 1
    session.save()

    screen = FakeScreen()
    app = Application.from_session(screen, session=Session.load())
    assert app.tabs.count() == 2
    assert app.tabs.active == 1
    assert app.model.cwd == sub


def test_quit_saves_session(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    from termfile.config.session import Session

    app, _ = make_app(tmp_path)
    app.handle_action("quit")
    loaded = Session.load()
    assert loaded.cwd == str(tmp_path)


def test_mark_and_clear_marked(tmp_path):
    for name in ("a.txt", "b.txt", "c.txt"):
        (tmp_path / name).write_text("x")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("mark")
    assert app.marked.count == 1
    app.model.move_down()
    app.handle_action("mark")
    assert app.marked.count == 2
    app.handle_action("mark")
    assert app.marked.count == 1
    app.handle_action("clear_marked")
    assert app.marked.count == 0


def test_marked_paths_used_for_copy(tmp_path):
    (tmp_path / "a.txt").write_text("data")
    app, _ = make_app(tmp_path)
    app.model.move_down()
    app.handle_action("mark")
    app.handle_action("copy")
    paths = app.clipboard.paths
    assert len(paths) == 1
    assert paths[0].name == "a.txt"


def test_quick_filter_types_and_narrows(tmp_path):
    (tmp_path / "alpha.log").write_text("x")
    (tmp_path / "beta.txt").write_text("x")
    app, _ = make_app(tmp_path)
    app.handle_action("quick_filter")
    assert app.input_mode == "quick_filter"
    app._feed_prompt("a")
    app._feed_prompt("l")
    assert app.model.count() == 1
    assert app.model.entries[0].name == "alpha.log"
    app._feed_prompt("z")
    assert app.model.count() == 0
    app._feed_prompt("backspace")
    assert app.model.count() == 1
    app._feed_prompt("escape")
    assert app.input_mode is None
    assert app.model.count() == 2  # filter cleared


def test_preview_toggle_flips_panel(tmp_path):
    app, _ = make_app(tmp_path)
    assert app.preview_panel is False
    app.handle_action("preview_toggle")
    assert app.preview_panel is True
    app.handle_action("preview_toggle")
    assert app.preview_panel is False


def test_quick_filter_commit_keeps_filter(tmp_path):
    (tmp_path / "keep.log").write_text("x")
    (tmp_path / "drop.txt").write_text("x")
    app, _ = make_app(tmp_path)
    app.handle_action("quick_filter")
    app._feed_prompt("keep")
    app._feed_prompt("enter")
    assert app.model.count() == 1
    assert app.input_mode is None


def test_quick_filter_escape_clears(tmp_path):
    (tmp_path / "keep.log").write_text("x")
    (tmp_path / "drop.txt").write_text("x")
    app, _ = make_app(tmp_path)
    app.handle_action("quick_filter")
    app._feed_prompt("keep")
    app._feed_prompt("escape")
    assert app.model.count() == 2
    assert app.model.filter == ""
