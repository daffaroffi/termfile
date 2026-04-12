"""Command palette: parse ``:command args`` strings and run them.

Commands execute against a minimal :class:`CommandContext` so the same
logic can be driven from the TUI command line, a scripted ``--exec``
mode, or unit tests.
"""
from __future__ import annotations

import shlex
from dataclasses import dataclass
from pathlib import Path

from ..ops.archives_ops import archive_many, extract_archive_to
from .errors import TermfileError

#: name -> (min_args, max_args or None, description)
COMMANDS: dict[str, tuple[int, int | None, str]] = {
    "cd": (0, 1, "change directory (cd .. to go up)"),
    "mkdir": (1, None, "create directory (mkdir foo/bar)"),
    "touch": (1, None, "create an empty file"),
    "rm": (1, None, "delete files (use trash when enabled)"),
    "cp": (2, None, "copy source to destination"),
    "mv": (2, None, "move source to destination"),
    "rename": (2, 2, "rename old new"),
    "chmod": (2, None, "change permissions (chmod 755 file)"),
    "ln": (2, None, "create symlink (ln target link)"),
    "find": (1, None, "search filenames below cwd"),
    "grep": (2, None, "search file contents (grep needle *.log)"),
    "du": (0, 1, "show disk usage of cwd or a path"),
    "sha256": (1, 1, "print the sha256 digest of a file"),
    "zip": (2, None, "create archive (zip out.zip file1 file2 ...)"),
    "extract": (1, 1, "extract an archive into the current directory"),
    "bookmark": (1, 2, "bookmark add|remove <path>"),
    "help": (0, 0, "show this help"),
}


@dataclass
class Command:
    """A parsed command."""

    name: str
    args: list[str]
    raw: str

    def describe(self) -> str:
        return COMMANDS.get(self.name, (0, None, "unknown command"))[2]


@dataclass
class CommandContext:
    """Everything a command needs to execute."""

    cwd: Path
    notify: callable = lambda message: None  # type: ignore[assignment]
    error: callable = lambda message: None  # type: ignore[assignment]
    trash_enabled: bool = True
    use_trash: callable = None  # type: ignore[assignment]

    def resolve(self, *parts: str) -> Path:
        """Resolve command args relative to cwd (tolerating ~)."""
        return Path(self.cwd).joinpath(*parts)


def parse_command(line: str) -> Command | None:
    """Parse a raw command line into a Command.

    Returns None for blank/comment lines. Unknown commands raise
    :class:`ValueError`.
    """
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    if line.startswith(":"):
        line = line[1:].strip()
    parts = shlex.split(line)
    if not parts:
        return None
    name = parts[0].lower()
    if name not in COMMANDS:
        raise ValueError(f"unknown command: {name} (try :help)")
    min_args, max_args, _desc = COMMANDS[name]
    args = parts[1:]
    if len(args) < min_args:
        raise ValueError(f"{name}: too few arguments")
    if max_args is not None and len(args) > max_args:
        raise ValueError(f"{name}: too many arguments")
    return Command(name=name, args=args, raw=line)


def command_help_text() -> str:
    lines = ["Available commands:", ""]
    for name in sorted(COMMANDS):
        _min, _max, desc = COMMANDS[name]
        lines.append(f"  :{name}  {desc}")
    return "\n".join(lines)


def execute(command: Command, ctx: CommandContext):
    """Run a parsed command against a context.

    Returns a short status message for the status bar.
    """
    from ..ops import buffers  # noqa: F401
    from ..ops.chmod import chmod_path
    from ..ops.delete import delete_path
    from ..ops.mkdir import mkdir_path, touch_path
    from ..ops.move import move_path
    from ..ops.rename import rename_path
    from ..ops.trash import trash_path
    from ..utils.checksum import checksum_file
    from ..utils.du import du_path
    from ..utils.grep import grep_files
    from ..utils.humanize import human_size
    from ..utils.search import find_files

    name = command.name
    args = command.args

    if name == "cd":
        target = args[0] if args else "."
        path = ctx.resolve(target).absolute()
        ctx.notify(f"cd {path}")
        return path
    if name == "mkdir":
        created = mkdir_path(ctx.resolve(args[0]))
        ctx.notify(f"created {created.name}")
        return created
    if name == "touch":
        created = touch_path(ctx.resolve(args[0]))
        ctx.notify(f"touched {created.name}")
        return created
    if name == "rm":
        removed = []
        for arg in args:
            path = ctx.resolve(arg)
            if ctx.use_trash and ctx.trash_enabled:
                removed.append(ctx.use_trash(path))
            else:
                delete_path(path)
                removed.append(path)
        ctx.notify(f"removed {len(removed)} item(s)")
        return removed
    if name == "cp":
        src = ctx.resolve(args[0])
        dst = ctx.resolve(args[1])
        from ..ops.copy import copy_path

        created = copy_path(src, dst)
        ctx.notify(f"copied to {created}")
        return created
    if name == "mv":
        src = ctx.resolve(args[0])
        dst = ctx.resolve(args[1])
        created = move_path(src, dst)
        ctx.notify(f"moved to {created}")
        return created
    if name == "rename":
        old = ctx.resolve(args[0])
        created = rename_path(old, args[1])
        ctx.notify(f"renamed to {created.name}")
        return created
    if name == "chmod":
        path = ctx.resolve(args[1])
        recursive = False
        rest = args[2:]
        if rest and rest[0] in ("-r", "--recursive"):
            recursive = True
        chmod_path(path, args[0], recursive=recursive)
        ctx.notify(f"chmod applied to {path.name}")
        return path
    if name == "ln":
        from ..core.symlinks import create_link

        created = create_link(args[0], ctx.resolve(args[1]))
        ctx.notify(f"link created: {created.name}")
        return created
    if name == "find":
        results = find_files(ctx.cwd, args[0])
        for result in results[:50]:
            ctx.notify(str(result.relative_to(ctx.cwd)))
        ctx.notify(f"{len(results)} result(s)")
        return results
    if name == "grep":
        needle = args[0]
        pattern = args[1] if len(args) > 1 else None
        matches = grep_files(ctx.cwd, needle, pattern=pattern)
        for match in matches[:20]:
            ctx.notify(match.render())
        ctx.notify(f"{len(matches)} match(es)")
        return matches
    if name == "du":
        target = ctx.resolve(args[0]) if args else ctx.cwd
        size = du_path(target)
        ctx.notify(f"{target}: {human_size(size)}")
        return size
    if name == "sha256":
        digest = checksum_file(ctx.resolve(args[0]))
        ctx.notify(digest)
        return digest
    if name == "zip":
        out = ctx.resolve(args[0])
        sources = [ctx.resolve(a) for a in args[1:]]
        archive_many(sources, out)
        ctx.notify(f"archive created: {out.name}")
        return out
    if name == "extract":
        extract_archive_to(ctx.resolve(args[0]), ctx.cwd)
        ctx.notify("archive extracted")
        return ctx.cwd
    if name == "bookmark":
        action = args[0]
        target = args[1] if len(args) > 1 else str(ctx.cwd)
        from ..config.bookmarks import Bookmarks

        store = Bookmarks().load()
        if action == "add":
            store.add(ctx.resolve(target))
            ctx.notify(f"bookmarked {target}")
        elif action == "remove":
            store.remove(ctx.resolve(target))
            ctx.notify(f"removed bookmark {target}")
        else:
            raise ValueError(f"bookmark: unknown action {action}")
        return None
    if name == "help":
        ctx.notify(command_help_text())
        return None
    raise ValueError(f"unhandled command: {name}")
