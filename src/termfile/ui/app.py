"""The termfile curses application.

``Application`` is written against a duck-typed *screen* object so tests
can drive it with a fake; ``run()`` wraps everything in ``curses.wrapper``
and owns the real terminal.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from ..config.bookmarks import Bookmarks
from ..config.defaults import Settings
from ..config.history import NavHistory
from ..config.loader import load_aliases, load_settings
from ..config.session import Session
from ..core.commands import CommandContext, execute, parse_command, set_aliases
from ..ops import buffers as buffer_ops
from ..ops.archives_ops import archive_many, extract_archive_to
from ..ops.copy import copy_path
from ..ops.delete import delete_path
from ..ops.journal import Journal, JournalEntry, KIND_CREATE, KIND_MKDIR, KIND_MOVE, KIND_RENAME
from ..ops.move import move_path
from ..ops.rename import rename_path
from ..ops.selection import Selection
from ..ops.trash import trash_path
from ..utils.grep import GrepOptions, grep_files
from ..utils.search import SearchOptions, find_files
from . import theme
from .dialogs import ConfirmDialog
from .filterbox import FilterBox
from .help import HELP_LINES
from .keymap import KeyMapper
from .layout import split_horizontal
from .model import FileListModel
from .preview import preview_text
from .pager import Pager
from .prompt import Prompt
from .tabs import TabSet
from .statusbar import header_text, prompt_prefix, status_text
from .view import (
    draw_header,
    draw_help,
    draw_list,
    draw_preview,
    draw_prompt,
    draw_status,
)

from ..utils.filetype import previewable  # noqa: E402

log = logging.getLogger("termfile.ui")


def _decode_key(code: int) -> str | None:
    """Map a curses key code to a symbolic name used by the key mapper."""
    import curses

    if code == -1:
        return None
    if 32 <= code < 127:
        return chr(code)
    if code == 27:
        return "escape"
    if code == 10 or code == 13 or code == curses.KEY_ENTER:
        return "enter"
    if code == 127 or code == curses.KEY_BACKSPACE:
        return "backspace"
    if code == curses.KEY_LEFT:
        return "left"
    if code == curses.KEY_RIGHT:
        return "right"
    if code == curses.KEY_UP:
        return "up"
    if code == curses.KEY_DOWN:
        return "down"
    if code == curses.KEY_HOME:
        return "home"
    if code == curses.KEY_END:
        return "end"
    if code == curses.KEY_PPAGE:
        return "page_up"
    if code == curses.KEY_NPAGE:
        return "page_down"
    if code == 4:
        return "ctrl_d"
    if code == 21:
        return "ctrl_u"
    if code == 9:
        return "tab"
    return None


class Application:
    """Ties together the model, input handling, and rendering."""

    VIEW_BROWSE = "browse"
    VIEW_HELP = "help"
    VIEW_PAGER = "pager"

    def __init__(self, screen, start_dir: str, settings: Settings | None = None):
        self.screen = screen
        self.settings = settings or load_settings()
        set_aliases(load_aliases().entries)
        self.tabs = TabSet(FileListModel(start_dir, self.settings))
        self.keymapper = KeyMapper(self.settings)
        self.prompt = Prompt()
        self.confirm = ConfirmDialog()
        self.clipboard = buffer_ops.Buffer()
        self.history = NavHistory(start_dir)
        self.bookmarks = Bookmarks().load()
        self.view = self.VIEW_BROWSE
        self.running = True
        self.message: str = ""
        self.error_message: str = ""
        self.input_mode: str | None = None  # None | command | filter | rename | mkdir | new_file | find | confirm
        self.find_results: list[Path] = []
        self.find_index = 0
        self.pager = Pager()
        self.journal = Journal()
        self.log_lines = []
        self.marked = Selection()
        self.quick_filter = FilterBox()
        self.preview_panel = bool(self.settings.preview_panel)

    @property
    def model(self) -> FileListModel:
        """The active tab's model."""
        return self.tabs.current()

    # -- lifecycle -----------------------------------------------------------

    def run(self) -> int:
        import curses

        try:
            if curses.has_colors() and self.settings.color:
                theme.init_colors()
        except Exception:  # pragma: no cover
            pass
        self.model.reload()
        self._redraw()
        while self.running:
            code = self.screen.getch()
            key = _decode_key(code)
            if key is not None:
                self._dispatch(key)
            self._redraw()
        return 0

    # -- input dispatch ------------------------------------------------------

    def _dispatch(self, key: str) -> None:
        if self.view == self.VIEW_PAGER:
            self._dispatch_pager(key)
            return

        if self.input_mode == "confirm":
            answer = self.confirm.feed(key)
            if answer is not None:
                self.input_mode = None
                if answer:
                    self._execute_confirm_action()
            return

        if self.input_mode:
            self._feed_prompt(key)
            return

        action = self.keymapper.resolve(key)
        if action:
            self.handle_action(action)

    def _feed_prompt(self, key: str) -> None:
        p = self.prompt
        if key == "enter":
            value = p.commit()
            mode = self.input_mode
            self.input_mode = None
            if value:
                self._submit_prompt(value)
            elif mode == "quick_filter":
                self.quick_filter.stop()
                self.model.clear_filter()
        elif key == "escape":
            if self.input_mode == "quick_filter":
                self.quick_filter.stop()
                self.model.clear_filter()
            self.input_mode = None
        elif key == "backspace":
            p.delete_before()
            if self.input_mode == "quick_filter":
                self.quick_filter.backspace()
                self.model.set_filter_substring(self.quick_filter.query)
        elif key == "left":
            p.move_left()
        elif key == "right":
            p.move_right()
        elif key == "home":
            p.move_home()
        elif key == "end":
            p.move_end()
        elif key == "ctrl_u":
            p.clear()
        elif key == "up":
            p.history_back()
        elif key == "down":
            p.history_forward()
        elif key == "tab":
            self._tab_complete()
        elif self.input_mode == "quick_filter":
            # type-ahead: characters filter the list in real time
            if key.isprintable():
                self.quick_filter.insert(key)
                p.insert_text(key)  # keep the prompt buffer in sync for commit
                self.model.set_filter_substring(self.quick_filter.query)
        elif key:
            # single chars from the keyboard, but also whole strings in
            # tests / paste scenarios
            p.insert_text(key)

    def _submit_prompt(self, value: str) -> None:
        mode = self.prompt.mode
        if mode == "command":
            try:
                command = parse_command(value)
                if command:
                    self._run_command(command.raw)
            except ValueError as exc:
                self.error_message = str(exc)
        elif mode == "filter":
            self.model.set_filter(value)
        elif mode == "rename":
            self._do_rename(value)
        elif mode == "mkdir":
            self._do_mkdir(value)
        elif mode == "new_file":
            self._do_touch(value)
        elif mode == "find":
            self._do_find(value)
        elif mode == "quick_filter":
            self.quick_filter.stop()
            self.model.set_filter_substring(value)

    # -- actions -------------------------------------------------------------

    def handle_action(self, action: str) -> None:
        if action == "quit":
            self._save_session()
            self.running = False
        elif action == "up":
            self.model.move_up()
        elif action == "down":
            self.model.move_down()
        elif action == "top":
            self.model.move_top()
        elif action == "bottom":
            self.model.move_bottom()
        elif action == "page_up":
            self.model.page_up()
        elif action == "page_down":
            self.model.page_down()
        elif action == "parent":
            self._goto_parent()
        elif action == "enter":
            self._open_cursor()
        elif action == "select":
            self.model.toggle_select()
        elif action == "select_all":
            self.model.select_all()
        elif action == "clear_selection":
            self.model.clear_selection()
        elif action == "copy":
            self._buffer_copy_or_cut(buffer_ops.MODE_COPY)
        elif action == "cut":
            self._buffer_copy_or_cut(buffer_ops.MODE_CUT)
        elif action == "paste":
            self._paste_buffer()
        elif action == "delete":
            self._ask_delete()
        elif action == "rename":
            self._open_prompt("rename", self.model.current_name())
        elif action == "mkdir":
            self._open_prompt("mkdir", "")
        elif action == "new_file":
            self._open_prompt("new_file", "")
        elif action == "toggle_hidden":
            self.model.toggle_hidden()
        elif action == "cycle_sort":
            self.model.cycle_sort()
        elif action == "filter":
            self._open_prompt("filter", self.model.filter)
        elif action == "clear_filter":
            self.model.clear_filter()
        elif action == "command":
            self._open_prompt("command", "")
        elif action == "help":
            self.view = self.VIEW_HELP if self.view != self.VIEW_HELP else self.VIEW_BROWSE
        elif action == "toggle_view":
            self.view = self.VIEW_BROWSE if self.view == self.VIEW_HELP else self.VIEW_HELP
        elif action == "bookmark_add":
            self.bookmarks.add(str(self.model.cwd))
            self.message = f"bookmarked {self.model.cwd.name}"
        elif action == "bookmark_list":
            self._show_bookmarks()
        elif action == "find":
            self._open_prompt("find", "")
        elif action == "extract":
            self._extract_cursor()
        elif action == "zip":
            self._zip_selection()
        elif action == "view":
            self._open_pager()
        elif action == "undo":
            self._undo_last()
        elif action == "tab_new":
            self._tab_new()
        elif action == "tab_next":
            self.tabs.next()
            self.model.reload()
        elif action == "tab_prev":
            self.tabs.previous()
            self.model.reload()
        elif action == "tab_close":
            self.tabs.close()
            self.model.reload()
        elif action == "cancel":
            self.keymapper.reset_pending()
        elif action == "toggle_theme":
            self.settings.color = not self.settings.color
        elif action == "quick_filter":
            self.quick_filter.start()
            self._open_prompt("quick_filter", self.model.filter)
        elif action == "mark":
            entry = self.model.cursor_entry()
            if entry is not None:
                marked = self.marked.toggle(entry.path)
                self.message = "marked" if marked else "unmarked"
        elif action == "clear_marked":
            self.marked.clear()
            self.message = "cleared marked items"
        elif action == "preview_toggle":
            self.preview_panel = not self.preview_panel

    # -- navigation ----------------------------------------------------------

    def _goto_parent(self) -> None:
        parent = self.model.cwd.parent
        if parent != self.model.cwd:
            self.history.visit(str(self.model.cwd))
            self.model.cd(parent)

    def _open_cursor(self) -> None:
        entry = self.model.cursor_entry()
        if entry is None:
            return
        if entry.is_dir:
            self.history.visit(str(self.model.cwd))
            self.model.cd(entry.path)
        elif entry.is_link:
            target = Path(os.readlink(entry.path))
            if not target.is_absolute():
                target = entry.path.parent / target
            if target.is_dir():
                self.history.visit(str(self.model.cwd))
                self.model.cd(target)
        else:
            self._shell_open(entry.path)

    def _shell_open(self, path: Path) -> None:
        """Open a file with xdg-open (best effort)."""
        if os.name == "nt":
            return
        import subprocess

        try:
            subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self.error_message = "no xdg-open available"

    # -- clipboard -----------------------------------------------------------

    def _target_paths(self) -> list[Path]:
        """Paths to operate on: marked set first, then range selection, then cursor."""
        if self.marked.count:
            return self.marked.paths()
        return [e.path for e in self.model.selection_or_cursor()]

    def _buffer_copy_or_cut(self, mode: str) -> None:
        paths = self._target_paths()
        if not paths:
            return
        self.clipboard.set(paths, mode)
        self.message = self.clipboard.describe()

    def _paste_buffer(self) -> None:
        if self.clipboard.is_empty():
            self.error_message = "clipboard kosong"
            return
        try:
            created = self.clipboard.paste_into(self.model.cwd)
            self.message = f"pasted {len(created)} item(s)"
        except Exception as exc:  # noqa: BLE001
            self.error_message = str(exc)
        self.model.reload()

    # -- tabs & undo ---------------------------------------------------------

    def _tab_new(self) -> None:
        if self.tabs.add_from(self.model.cwd, self.settings):
            self.message = f"tab {self.tabs.count()}"
        else:
            self.error_message = "tab limit reached"

    def _undo_last(self) -> None:
        entry = self.journal.undo_last()
        if entry:
            self.message = f"undo: {entry.describe()}"
        else:
            self.message = "nothing to undo"
        self.model.reload()

    # -- file ops ------------------------------------------------------------

    def _ask_delete(self) -> None:
        paths = self._target_paths()
        if not paths:
            return
        self.confirm.reset(
            f"Hapus {len(paths)} item? (trash={self.settings.use_trash})",
            default=False,
        )
        self.input_mode = "confirm"
        self._confirm_pending = ("delete", paths)

    def _execute_confirm_action(self) -> None:
        pending = getattr(self, "_confirm_pending", None)
        if not pending:
            return
        kind, paths = pending
        self._confirm_pending = None
        if kind == "delete":
            try:
                for path in paths:
                    if self.settings.use_trash:
                        trash_path(path)
                    else:
                        delete_path(path)
                self.message = f"deleted {len(paths)} item(s)"
            except Exception as exc:  # noqa: BLE001
                self.error_message = str(exc)
            self.marked.clear()
            self.model.reload()

    def _do_rename(self, new_name: str) -> None:
        entry = self.model.cursor_entry()
        if not entry:
            return
        try:
            created = rename_path(entry.path, new_name)
            self.journal.record(JournalEntry(KIND_RENAME, entry.path, extra=created))
            self.message = f"renamed to {created.name}"
        except Exception as exc:  # noqa: BLE001
            self.error_message = str(exc)
        self.model.reload()

    def _do_mkdir(self, name: str) -> None:
        try:
            target = self.model.cwd / name
            target.mkdir(parents=True, exist_ok=True)
            self.journal.record(JournalEntry(KIND_MKDIR, target))
            self.message = f"created {name}"
        except OSError as exc:
            self.error_message = str(exc)
        self.model.reload()

    def _do_touch(self, name: str) -> None:
        try:
            target = self.model.cwd / name
            target.touch(exist_ok=True)
            self.journal.record(JournalEntry(KIND_CREATE, target))
            self.message = f"created {name}"
        except OSError as exc:
            self.error_message = str(exc)
        self.model.reload()

    def _zip_selection(self) -> None:
        paths = self._target_paths()
        if not paths:
            return
        out = self.model.cwd / ((self.model.current_name() or "archive") + ".zip")
        try:
            archive_many(paths, out)
            self.message = f"archived to {out.name}"
        except Exception as exc:  # noqa: BLE001
            self.error_message = str(exc)
        self.model.reload()

    def _extract_cursor(self) -> None:
        entry = self.model.cursor_entry()
        if not entry or entry.is_dir:
            return
        try:
            extract_archive_to(entry.path, self.model.cwd)
            self.message = "extracted"
        except Exception as exc:  # noqa: BLE001
            self.error_message = str(exc)
        self.model.reload()

    # -- pager ---------------------------------------------------------------

    def _open_pager(self) -> None:
        entry = self.model.cursor_entry()
        if not entry or entry.is_dir or not previewable(entry.name):
            return
        lines = preview_text(entry.path, self.settings.preview_max_bytes)
        self.pager.load(lines, title=entry.name)
        self.view = self.VIEW_PAGER

    def _dispatch_pager(self, key: str) -> None:
        height = max(1, self.screen.getmaxyx()[0] - 1)
        if key in ("q", "escape"):
            self.view = self.VIEW_BROWSE
        elif key in ("j", "down"):
            self.pager.scroll_down(height)
        elif key in ("k", "up"):
            self.pager.scroll_up()
        elif key in (" ", "page_down"):
            self.pager.page_down(height)
        elif key in ("b", "page_up"):
            self.pager.page_up(height)
        elif key in ("g", "home"):
            self.pager.go_home()
        elif key in ("G", "end"):
            self.pager.go_end(height)
        elif key == "/":
            self._pager_search_key = ""
        elif key.isprintable():
            self._pager_search_key = getattr(self, "_pager_search_key", "") + key
            self.pager.search(self._pager_search_key)

    # -- prompts -------------------------------------------------------------

    def _open_prompt(self, mode: str, initial: str) -> None:
        self.prompt.reset(initial, mode=mode)
        self.input_mode = mode

    def _tab_complete(self) -> None:
        """Simple prefix completion over current entries."""
        prefix = self.prompt.buffer
        names = [e.name for e in self.model.entries if e.name.startswith(prefix)]
        if len(names) == 1:
            self.prompt.buffer = names[0]
            self.prompt.cursor = len(names[0])

    # -- find ----------------------------------------------------------------

    def _do_find(self, needle: str) -> None:
        try:
            self.find_results = find_files(self.model.cwd, needle, SearchOptions(max_results=200))
        except Exception as exc:  # noqa: BLE001
            self.error_message = str(exc)
            return
        if not self.find_results:
            self.message = "no matches"
            return
        self.find_index = 0
        self._jump_to_find()

    def _jump_to_find(self) -> None:
        if not self.find_results:
            return
        target = self.find_results[self.find_index]
        if target.is_dir():
            self.model.cd(target)
        else:
            self.model.cd(target.parent)
            self.model.set_filter(target.name)

    # -- bookmarks -----------------------------------------------------------

    def _show_bookmarks(self) -> None:
        items = self.bookmarks.list()
        if not items:
            self.message = "no bookmarks (b to add current dir)"
            return
        self.message = " | ".join(items)

    # -- command palette -----------------------------------------------------

    def _run_command(self, raw: str) -> None:
        ctx = CommandContext(
            cwd=self.model.cwd,
            notify=lambda msg: self._notify(msg),
            error=lambda msg: self._notify(msg),
            trash_enabled=self.settings.use_trash,
            use_trash=trash_path,
        )
        try:
            command = parse_command(raw)
            if command is None:
                return
            result = execute(command, ctx)
            if isinstance(result, Path) and command.name == "cd":
                self.model.cd(result)
                self.history.visit(str(self.model.cwd))
            self.model.reload()
        except Exception as exc:  # noqa: BLE001
            self.error_message = str(exc)

    def _notify(self, message: str) -> None:
        self.message = message

    # -- session -------------------------------------------------------------

    def _save_session(self) -> None:
        try:
            session = Session()
            session.cwd = str(self.model.cwd)
            session.tabs = [t.model.cwd.as_posix() for t in self.tabs.tabs]
            session.active_tab = self.tabs.active
            session.sort_mode = self.settings.sort_mode
            session.show_hidden = self.settings.show_hidden
            session.save()
        except Exception as exc:  # noqa: BLE001
            log.debug("session save failed: %s", exc)

    @classmethod
    def from_session(
        cls,
        screen,
        settings: Settings | None = None,
        session: Session | None = None,
    ) -> "Application":
        """Build an Application restoring a previous session."""
        session = session or Session.load()
        settings = settings or load_settings()
        settings.sort_mode = session.sort_mode
        settings.show_hidden = session.show_hidden
        app = cls(screen, session.cwd or os.getcwd(), settings)
        if session.tabs:
            for directory in session.tabs[1:]:
                if Path(directory).is_dir():
                    app.tabs.add_from(directory, settings)
            app.tabs.switch(min(session.active_tab, app.tabs.count() - 1))
        app.model.reload()
        return app

    # -- rendering -----------------------------------------------------------

    def _redraw(self) -> None:
        import curses

        height, width = self.screen.getmaxyx()
        try:
            if self.view == self.VIEW_HELP:
                self._draw_help_view(height, width)
                return
            if self.view == self.VIEW_PAGER:
                self._draw_pager_view(height, width)
                return
            self._draw_browse_view(height, width)
        except curses.error:
            pass
        curses.doupdate()

    def _draw_browse_view(self, height: int, width: int) -> None:
        import curses

        header = self.screen.subwin(1, width, 0, 0)
        body_height = max(1, height - 3)
        list_win = self.screen.subwin(body_height, width, 1, 0)
        status = self.screen.subwin(1, width, height - 2, 0)
        prompt_win = self.screen.subwin(1, width, height - 1, 0)

        columns = None
        if self.settings.detail_columns:
            columns = ["mode", "size", "date"]
        preview_win = None
        if self.preview_panel:
            list_rect, preview_rect = split_horizontal(body_height, width, self.settings.preview_ratio)
            list_win = self.screen.subwin(list_rect.height, list_rect.width, 1 + list_rect.y, list_rect.x)
            preview_win = self.screen.subwin(preview_rect.height, preview_rect.width, 1 + preview_rect.y, preview_rect.x)

        draw_header(header, self.model, self.view)
        draw_list(list_win, self.model, columns)
        if preview_win is not None:
            lines: list[str] = []
            entry = self.model.cursor_entry()
            if entry is not None and not entry.is_dir and previewable(entry.name):
                lines = preview_text(entry.path, self.settings.preview_max_bytes)
            draw_preview(preview_win, lines)

        extra = f"{self.marked.count} marked" if self.marked.count else ""
        buffer_desc = self.clipboard.describe()
        text = status_text(self.model, buffer_desc, self.message or self.error_message, extra)
        draw_status(status, text, error=bool(self.error_message))

        if self.input_mode == "confirm":
            draw_prompt(prompt_win, prompt_prefix("confirm"), self.confirm.render(), 0)
        elif self.input_mode:
            prefix = prompt_prefix(self.prompt.mode)
            draw_prompt(prompt_win, prefix, self.prompt.buffer, self.prompt.cursor)
        else:
            prompt_win.erase()
            prompt_win.noutrefresh()

    def _draw_help_view(self, height: int, width: int) -> None:
        import curses

        help_win = self.screen.subwin(max(1, height - 1), width, 0, 0)
        draw_help(help_win, HELP_LINES)
        footer = self.screen.subwin(1, width, height - 1, 0)
        draw_status(footer, "? atau q untuk kembali ke browser")

    def _draw_pager_view(self, height: int, width: int) -> None:
        import curses

        pager_win = self.screen.subwin(max(1, height - 1), width, 0, 0)
        visible = self.pager.visible(height - 1)
        header_line = f"{self.pager.title}  [{self.pager.progress_pct(height - 1)}%]"
        draw_help(pager_win, [header_line, ""] + visible)
        footer = self.screen.subwin(1, width, height - 1, 0)
        draw_status(footer, "j/k scroll, / cari, q keluar")


def run(start_dir: str, config_path: str | None = None, color: bool = True) -> int:
    """Launch the curses application."""
    import curses

    settings = load_settings(explicit_path=config_path)
    settings.color = color

    def _main(screen):
        screen.keypad(True)
        app = Application(screen, start_dir, settings)
        return app.run()

    try:
        return curses.wrapper(_main)
    except Exception:  # pragma: no cover - depends on terminal quirks
        logging.getLogger("termfile").exception("TUI crashed")
        return 1
