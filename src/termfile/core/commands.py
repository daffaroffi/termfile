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
    "wc": (1, 1, "count lines, words and bytes of a file"),
    "tail": (1, 2, "show the last lines of a file (tail file [count])"),
    "head": (1, 2, "show the first lines of a file (head file [count])"),
    "cat": (1, 1, "print a file's text"),
    "diff": (2, 2, "unified diff between two files"),
    "cleanup": (0, 3, "prune old files (cleanup [days] [pattern] [--delete])"),
    "rotate": (1, 2, "rotate a log file (rotate path [size-bytes])"),
    "chown": (3, 3, "chown owner:group path"),
    "echo": (1, None, "print text to the status line"),
    "ls": (0, 1, "list directory contents"),
    "history": (0, 0, "show command history"),
    "inspect": (1, 1, "show a detailed summary of a file"),
    "dupes": (0, 2, "find duplicate files (dupes [min-size] [--delete])"),
    "mirror": (2, 3, "mirror source to destination (mirror src dst [--delete-extra])"),
    "tree": (0, 2, "print a directory tree (tree [path] [depth])"),
    "compare": (2, 2, "compare two directories (compare left right)"),
    "trash": (0, 1, "list trash or restore (trash [--restore name])"),
    "atomic": (2, None, "atomically write text to a file (atomic file text...)"),
    "replace": (2, None, "bulk find-and-replace (replace needle new [glob] [--regex])"),
    "eol": (1, 2, "normalize line endings (eol file [lf|crlf])"),
    "split": (2, 2, "split a text file into chunks (split file lines)"),
    "join": (2, None, "join files into one (join dest file1 file2 ...)"),
    "sort": (0, 1, "set list sort mode (sort [name|size|mtime|ext|type])"),
    "audit": (0, 1, "scan for risky permissions (audit [path])"),
    "perms": (1, 1, "show permission summary (perms path)"),
    "manifest": (0, 1, "write a sha256 manifest (manifest [path])"),
    "verify": (0, 1, "verify files against a manifest (verify [path])"),
    "backup": (2, 2, "create a tar backup (backup src backup_dir)"),
    "prune": (2, 2, "prune old backups (prune backup_dir keep)"),
    "gzip": (1, 1, "compress a file (gzip path)"),
    "gunzip": (1, 1, "decompress a gzip file (gunzip path.gz)"),
    "df": (0, 1, "show disk usage (df [path])"),
    "top": (0, 2, "largest directories (top [limit] [path])"),
    "emptydirs": (0, 2, "find empty directories (emptydirs [path] [--delete])"),
    "report": (0, 2, "directory statistics (report [path] [--json|--csv])"),
    "mtime": (1, 2, "set or show mtime (mtime path [epoch])"),
    "age": (1, 1, "show seconds since last modified (age path)"),
    "brename": (1, 2, "batch rename with {n} or s/old/new/ (brename pattern [glob])"),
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
    aliases: dict[str, str] | None = None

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
    line = expand_aliases(line)
    line = line.strip()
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


def expand_aliases(line: str, aliases: dict[str, str] | None = None) -> str:
    """Expand the leading token when it matches a configured alias.

    Uses the module-level registry populated by :func:`set_aliases` (called
    by the TUI and scripting engine from config).
    """
    aliases = aliases if aliases is not None else _ACTIVE_ALIASES
    if not aliases:
        return line
    parts = shlex.split(line)
    if not parts or parts[0] not in aliases:
        return line
    replacement = aliases[parts[0]]
    rest = line[len(parts[0]):]
    return (replacement + rest).strip()


_ACTIVE_ALIASES: dict[str, str] = {}


def set_aliases(aliases: dict[str, str] | None) -> None:
    """Set the active alias map for command parsing."""
    global _ACTIVE_ALIASES
    _ACTIVE_ALIASES = dict(aliases or {})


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
    from .textcmds import cat_text, head_lines, tail_lines, word_count

    name = command.name
    args = command.args

    if name == "cd":
        target = args[0] if args else "."
        path = ctx.resolve(target).resolve()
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
    if name == "wc":
        counts = word_count(ctx.resolve(args[0]))
        ctx.notify(f"{counts['lines']} lines, {counts['words']} words, {counts['bytes']} bytes")
        return counts
    if name == "tail":
        count = int(args[1]) if len(args) > 1 else 10
        for line in tail_lines(ctx.resolve(args[0]), count):
            ctx.notify(line)
        return None
    if name == "head":
        count = int(args[1]) if len(args) > 1 else 10
        for line in head_lines(ctx.resolve(args[0]), count):
            ctx.notify(line)
        return None
    if name == "cat":
        ctx.notify(cat_text(ctx.resolve(args[0])))
        return None
    if name == "diff":
        from ..utils.diff import diff_files

        diff = diff_files(ctx.resolve(args[0]), ctx.resolve(args[1]))
        if not diff:
            ctx.notify("files are identical")
        else:
            ctx.notify(diff[:2000])
        return diff
    if name == "cleanup":
        from ..utils.cleanup import CleanupOptions, prune_old_files

        days = int(args[0]) if len(args) > 0 else 30
        pattern = args[1] if len(args) > 1 else None
        delete = bool(args) and args[-1] == "--delete"
        options = CleanupOptions(older_than_days=days, pattern=pattern, dry_run=not delete)
        removed = prune_old_files(ctx.cwd, options)
        mode = "would delete" if not delete else "deleted"
        ctx.notify(f"{mode} {len(removed)} file(s)")
        return removed
    if name == "rotate":
        from ..utils.rotating import rotate_log

        size = int(args[1]) if len(args) > 1 else 10 * 1024 * 1024
        result = rotate_log(ctx.resolve(args[0]), max_size_bytes=size)
        if result.rotated:
            ctx.notify(f"rotated {len(result.rotated)} file(s)")
        else:
            ctx.notify("log below threshold, nothing to rotate")
        return result
    if name == "chown":
        from ..ops.chown import chown_path, resolve_group, resolve_user

        user_group = args[0]
        path = ctx.resolve(args[1])
        recursive = len(args) > 2 and args[2] in ("-r", "--recursive")
        if ":" in user_group:
            user, group = user_group.split(":", 1)
        else:
            user, group = user_group, None
        chown_path(path, user=user or None, group=group or None, recursive=recursive)
        ctx.notify(f"chown applied to {path.name}")
        return path
    if name == "echo":
        ctx.notify(" ".join(args))
        return None
    if name == "ls":
        target = ctx.resolve(args[0]) if args else ctx.cwd
        for name in sorted(p.name for p in target.iterdir() if not p.name.startswith(".")):
            ctx.notify(name)
        return None
    if name == "history":
        for entry in reversed(getattr(ctx, "history", []) or []):
            ctx.notify(entry)
        return None
    if name == "inspect":
        from ..core.inspect import inspect_path, render_inspect

        info = inspect_path(ctx.resolve(args[0]))
        ctx.notify(render_inspect(info))
        return info
    if name == "dupes":
        from ..ops.find_dupes import find_duplicates

        min_size = int(args[0]) if args and args[0].isdigit() else 0
        delete = bool(args) and args[-1] == "--delete"
        result = find_duplicates(ctx.cwd, min_size=min_size)
        for group in result.groups:
            ctx.notify(f"{group.size} bytes: " + ", ".join(p.name for p in group.paths))
            if delete:
                for extra in group.paths[1:]:
                    extra.unlink()
        ctx.notify(
            f"{result.total_duplicates()} duplicates, "
            f"{result.reclaimable_bytes()} bytes reclaimable"
        )
        return result
    if name == "mirror":
        from ..ops.mirror import mirror_tree

        src = ctx.resolve(args[0])
        dst = ctx.resolve(args[1])
        delete_extra = len(args) > 2 and args[2] == "--delete-extra"
        result = mirror_tree(src, dst, delete_extra=delete_extra)
        ctx.notify(result.summary())
        return result
    if name == "tree":
        from ..utils.tree import build_tree

        target = ctx.resolve(args[0]) if args else ctx.cwd
        depth = int(args[1]) if len(args) > 1 else None
        for line in build_tree(target, max_depth=depth):
            ctx.notify(line)
        ctx.notify(f"tree of {target}")
        return None
    if name == "compare":
        from ..core.dircmp import compare_dirs

        result = compare_dirs(ctx.resolve(args[0]), ctx.resolve(args[1]))
        for line in result.render().splitlines():
            ctx.notify(line)
        return result
    if name == "trash":
        from ..ops.trashrestore import list_trash, restore_item

        if args and args[0] == "--restore":
            name = args[1] if len(args) > 1 else ""
            items = list_trash()
            match = next((i for i in items if i.name == name), None)
            if match is None:
                raise ValueError(f"trash: no such item {name}")
            restored = restore_item(match, force_original=False)
            ctx.notify(f"restored {restored.name} to cwd")
            return restored
        for item in list_trash()[:20]:
            ctx.notify(f"{item.name}  (was {item.original})")
        return None
    if name == "atomic":
        from ..ops.atomic import atomic_write

        target = ctx.resolve(args[0])
        content = " ".join(args[1:]) + "\n"
        atomic_write(target, content.encode())
        ctx.notify(f"atomically wrote {target.name}")
        return target
    if name == "replace":
        from ..utils.textbulk import replace_in_files

        needle = args[0]
        replacement = args[1]
        glob_pattern = args[2] if len(args) > 2 and not args[2].startswith("--") else None
        regex = any(a == "--regex" for a in args)
        result = replace_in_files(ctx.cwd, needle, replacement, glob_pattern, regex=regex)
        ctx.notify(result.summary())
        return result
    if name == "eol":
        from ..utils.textbulk import normalize_line_endings

        newline = {"crlf": "\r\n", "lf": "\n"}.get(args[1], "\n") if len(args) > 1 else "\n"
        written = normalize_line_endings(ctx.resolve(args[0]), newline)
        ctx.notify(f"normalized {args[0]} ({written} bytes)")
        return written
    if name == "split":
        from ..utils.textbulk import split_file

        chunks = split_file(ctx.resolve(args[0]), int(args[1]))
        ctx.notify(f"split into {len(chunks)} chunk(s)")
        return chunks
    if name == "join":
        from ..utils.textbulk import join_files

        dest = ctx.resolve(args[0])
        sources = [ctx.resolve(a) for a in args[1:]]
        lines = join_files(sources, dest)
        ctx.notify(f"joined {len(sources)} file(s) into {dest.name} ({lines} lines)")
        return dest
    if name == "sort":
        from ..core.sorting import SORT_MODES

        mode = args[0] if args else None
        if mode is None or mode not in SORT_MODES:
            ctx.notify("sort modes: " + ", ".join(SORT_MODES))
            return mode or ""
        ctx.notify(f"sort mode set to {mode}")
        return mode
    if name == "audit":
        from ..utils.security import audit_tree

        target = ctx.resolve(args[0]) if args else ctx.cwd
        report = audit_tree(target)
        for finding in report.findings[:50]:
            ctx.notify(finding.render())
        ctx.notify(report.summary())
        return report
    if name == "perms":
        from ..utils.security import permission_summary

        text = permission_summary(ctx.resolve(args[0]))
        ctx.notify(text)
        return text
    if name == "manifest":
        from ..utils.manifest import create_manifest

        target = ctx.resolve(args[0]) if args else ctx.cwd
        manifest = create_manifest(target)
        ctx.notify(f"manifest written: {manifest.name}")
        return manifest
    if name == "verify":
        from ..utils.manifest import verify_manifest

        target = ctx.resolve(args[0]) if args else ctx.cwd
        result = verify_manifest(target)
        for path in result.mismatched + result.missing:
            ctx.notify(f"FAIL {path}")
        ctx.notify(result.summary())
        return result
    if name == "backup":
        from ..utils.backup import create_backup

        src = ctx.resolve(args[0])
        backup_dir = ctx.resolve(args[1])
        result = create_backup(src, backup_dir)
        ctx.notify(result.summary())
        return result
    if name == "prune":
        from ..utils.backup import prune_backups

        backup_dir = ctx.resolve(args[0])
        removed = prune_backups(backup_dir, keep=int(args[1]))
        ctx.notify(f"pruned {len(removed)} old backup(s)")
        return removed
    if name == "gzip":
        from ..utils.compress import gzip_file

        result = gzip_file(ctx.resolve(args[0]))
        pct = int((1 - result.ratio) * 100)
        ctx.notify(f"compressed to {result.dest.name} ({pct}% smaller)")
        return result.dest
    if name == "gunzip":
        from ..utils.compress import gunzip_file

        result = gunzip_file(ctx.resolve(args[0]))
        ctx.notify(f"decompressed to {result.dest.name}")
        return result.dest
    if name == "df":
        from ..utils.fsinfo import disk_usage

        target = ctx.resolve(args[0]) if args else ctx.cwd
        usage = disk_usage(target)
        ctx.notify(usage.render())
        return usage
    if name == "top":
        from ..utils.fsinfo import largest_subdirectories
        from ..utils.humanize import human_size

        limit = int(args[0]) if args and args[0].isdigit() else 10
        target = ctx.resolve(args[-1]) if len(args) > 1 else ctx.cwd
        for name, size in largest_subdirectories(target, limit):
            ctx.notify(f"{name}: {human_size(size)}")
        return None
    if name == "emptydirs":
        from ..utils.emptydirs import prune_empty_dirs

        delete = bool(args) and args[-1] == "--delete"
        target = ctx.resolve(args[0]) if args and args[0] != "--delete" else ctx.cwd
        result = prune_empty_dirs(target, dry_run=not delete)
        for path in result.empty[:30]:
            ctx.notify(str(path))
        ctx.notify(result.summary())
        return result
    if name == "report":
        from ..utils.report import build_report

        fmt = next((a for a in args if a in ("--json", "--csv")), None)
        target = ctx.resolve(args[0]) if args and not args[0].startswith("--") else ctx.cwd
        report = build_report(target)
        if fmt == "--json":
            ctx.notify(report.to_json())
        elif fmt == "--csv":
            ctx.notify(report.to_csv())
        else:
            ctx.notify(report.render())
        return report
    if name == "mtime":
        from ..ops.timestamps import read_timestamps, set_mtime

        target = ctx.resolve(args[0])
        if len(args) > 1:
            info = set_mtime(target, float(args[1]))
            ctx.notify(info.render())
            return info
        info = read_timestamps(target)
        ctx.notify(info.render())
        return info
    if name == "age":
        from ..ops.timestamps import age_seconds

        seconds = age_seconds(ctx.resolve(args[0]))
        ctx.notify(f"{seconds:.0f} seconds since last modified")
        return seconds
    if name == "brename":
        from ..ui.rename_batch import apply_plan, build_plan

        pattern = args[0]
        glob_pattern = args[1] if len(args) > 1 else "*"
        names = sorted(p.name for p in ctx.cwd.glob(glob_pattern) if p.is_file())
        plan = build_plan(names, pattern)
        if not plan.valid:
            raise ValueError(f"brename: invalid plan: {'; '.join(plan.conflicts)}")
        applied = apply_plan(plan, ctx.cwd)
        ctx.notify(f"renamed {len(applied)} file(s)")
        return applied
    if name == "help":
        ctx.notify(command_help_text())
        return None
    raise ValueError(f"unhandled command: {name}")
