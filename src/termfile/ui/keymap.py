"""Map raw key presses to application actions.

Actions are simple strings; the application decides what each action
does. Multi-character bindings (e.g. ``gg``, ``ZZ``) are supported via a
pending-key buffer.
"""
from __future__ import annotations

from ..config.defaults import Settings

#: Default bindings, overridable per-action.
DEFAULT_BINDINGS: dict[str, str] = {
    "j": "down",
    "k": "up",
    "h": "parent",
    "l": "enter",
    "g": "top",  # single 'g' acts immediately; 'gg' also lands on top
    "G": "bottom",
    "ctrl_d": "page_down",
    "ctrl_u": "page_up",
    " ": "select",
    "y": "copy",
    "x": "cut",
    "p": "paste",
    "d": "delete",
    "r": "rename",
    "m": "mkdir",
    "n": "new_file",
    "t": "touch",
    ".": "toggle_hidden",
    "s": "cycle_sort",
    "/": "filter",
    "\\": "clear_filter",
    ":": "command",
    "?": "help",
    "a": "select_all",
    "c": "clear_selection",
    "q": "quit",
    "b": "bookmark_add",
    "B": "bookmark_list",
    "f": "find",
    "e": "extract",
    "z": "zip",
    "v": "view",
    "u": "undo",
    "T": "tab_new",
    "]": "tab_next",
    "[": "tab_prev",
    "U": "tab_close",
    "Q": "quick_filter",
    "M": "mark",
    "C": "clear_marked",
    "P": "preview_toggle",
    "enter": "enter",
    "backspace": "parent",
    "home": "top",
    "end": "bottom",
    "left": "parent",
    "right": "enter",
    "up": "up",
    "down": "down",
    "page_up": "page_up",
    "page_down": "page_down",
    "escape": "cancel",
    "tab": "toggle_view",
}

#: Multi-key sequences; the first key alone is harmless but waits.
SEQUENCES: dict[tuple[str, ...], str] = {
    ("g", "g"): "top",
    ("Z", "Z"): "quit",
    ("z", "z"): "quit",
}


class KeyMapper:
    """Resolves key presses into actions, handling multi-key sequences."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self._bindings: dict[str, str] = dict(DEFAULT_BINDINGS)
        self._apply_settings()
        self._pending: list[str] = []

    def _apply_settings(self) -> None:
        mapping = {
            "key_up": "up", "key_down": "down", "key_parent": "parent",
            "key_enter": "enter", "key_quit": "quit", "key_copy": "copy",
            "key_cut": "cut", "key_paste": "paste", "key_delete": "delete",
            "key_rename": "rename", "key_mkdir": "mkdir", "key_hidden": "toggle_hidden",
            "key_search": "filter", "key_command": "command", "key_help": "help",
            "key_select": "select", "key_sort": "cycle_sort",
        }
        for attr, action in mapping.items():
            value = getattr(self.settings, attr, None)
            if value:
                self._bindings[value] = action

    def reset_pending(self) -> None:
        self._pending = []

    def resolve(self, key: str) -> str | None:
        """Map a single key to an action, or None when no binding exists.

        Multi-key sequences are consumed across calls; when the first
        key starts a sequence, None is returned and the key is buffered.
        """
        if key in ("escape", "cancel"):
            self._pending = []
            return None

        if self._pending:
            sequence = tuple(self._pending + [key])
            action = SEQUENCES.get(sequence)
            self._pending = []
            if action:
                return action
            # Not a known sequence; fall through and try the key alone.

        starts_sequence = any(seq[0] == key for seq in SEQUENCES)
        if starts_sequence:
            self._pending = [key]
            return None

        return self._bindings.get(key)

    def action_name(self, key: str) -> str:
        """Return the canonical name of a default key (for help text)."""
        return self._bindings.get(key, "unknown")
