"""Command-line entry point for termfile.

Parses arguments, wires up configuration, and launches the curses UI.
The TUI is only imported lazily so that ``termfile --version`` and other
non-interactive paths work even when curses is unavailable (e.g. Windows).
"""
from __future__ import annotations

import argparse
import os
import sys

from .version import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="termfile",
        description="Terminal-based file manager for servers (zero dependencies).",
    )
    parser.add_argument(
        "start_dir",
        nargs="?",
        default=None,
        help="directory to open on startup (default: current directory)",
    )
    parser.add_argument(
        "-c", "--config",
        default=None,
        help="path to an explicit config file",
    )
    parser.add_argument(
        "-s", "--no-color",
        action="store_true",
        help="disable color output",
    )
    parser.add_argument(
        "-e", "--exec",
        metavar="SCRIPT",
        default=None,
        help="run commands non-interactively (:mkdir x, :sha256 f, ...)",
    )
    parser.add_argument(
        "-f", "--file",
        metavar="FILE",
        default=None,
        help="read commands from a script file (with --exec)",
    )
    parser.add_argument(
        "--dump-config",
        action="store_true",
        help="print the effective settings and exit",
    )
    parser.add_argument(
        "-r", "--resume",
        action="store_true",
        help="restore the previous session (tabs and directory)",
    )
    parser.add_argument(
        "-l", "--list",
        action="store_true",
        help="print a directory listing and exit (scripting friendly)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit JSON output (with --list or --checksum)",
    )
    parser.add_argument(
        "-a", "--all",
        action="store_true",
        help="include hidden entries (with --list)",
    )
    parser.add_argument(
        "--du",
        metavar="PATH",
        default=None,
        help="print disk usage for a path and exit",
    )
    parser.add_argument(
        "--checksum",
        metavar="PATH",
        default=None,
        help="print the sha256 checksum of a file and exit",
    )
    parser.add_argument(
        "--grep",
        metavar="PATTERN",
        default=None,
        help="search file contents under start_dir and print matches",
    )
    parser.add_argument(
        "--watch",
        metavar="N",
        type=int,
        default=None,
        help="watch start_dir for changes and print events for N polls",
    )
    parser.add_argument(
        "--completions",
        metavar="SHELL",
        default=None,
        help="print a completion script for bash, zsh or fish and exit",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"termfile {__version__}",
    )
    return parser


def resolve_start_dir(start_dir: str | None) -> str:
    """Return an absolute, existing directory to open."""
    if start_dir is None:
        return os.path.abspath(os.getcwd())
    path = os.path.abspath(os.path.expanduser(start_dir))
    if not os.path.isdir(path):
        sys.stderr.write(f"termfile: {path}: not a directory\n")
        sys.exit(1)
    return path


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    start_dir = resolve_start_dir(args.start_dir)
    os.chdir(start_dir)

    if args.dump_config:
        from .config.loader import load_settings

        print(load_settings(explicit_path=args.config).to_ini())
        return 0

    if args.watch is not None:
        return _run_watch(args.watch, start_dir)

    if args.completions:
        from .cli_complete import completion_script

        print(completion_script(args.completions))
        return 0

    if args.list or args.du or args.checksum or args.grep:
        return _run_oneshot(args, start_dir)

    if args.exec is not None:
        return _run_scripted(args.exec, args.file, start_dir)

    if args.resume:
        from .config.session import Session

        try:
            session = Session.load()
            if session.cwd and os.path.isdir(session.cwd):
                start_dir = session.cwd
        except Exception:
            pass

    try:
        from .ui.app import run
    except ImportError as exc:
        sys.stderr.write(f"termfile: cannot start TUI: {exc}\n")
        return 1

    return run(start_dir=start_dir, config_path=args.config, color=not args.no_color)


def _run_oneshot(args, cwd: str) -> int:
    """Run a single non-interactive command and print the result."""
    from .core.oneshot import checksum_output, du_output, grep_output, list_output

    try:
        if args.checksum:
            print(checksum_output(args.checksum, as_json=args.json))
            return 0
        if args.du:
            print(du_output(args.du))
            return 0
        if args.grep:
            print(grep_output(args.grep, cwd))
            return 0
        if args.list:
            print(list_output(cwd, show_hidden=args.all, as_json=args.json))
            return 0
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write(f"termfile: {exc}\n")
        return 2
    return 0


def _run_watch(polls: int, cwd: str) -> int:
    """Poll the directory and print change events."""
    from .utils.watcher import Watcher

    watcher = Watcher(cwd, interval=1.0, on_event=lambda e: print(e.render()))
    try:
        watcher.run(iterations=polls)
    except KeyboardInterrupt:
        return 130
    return 0


def _run_scripted(script: str, script_file: str | None, cwd: str) -> int:
    """Execute a --exec script (inline or from a file)."""
    from .core.scripting import run_script

    if script_file:
        try:
            with open(script_file, encoding="utf-8") as handle:
                script = handle.read()
        except OSError as exc:
            sys.stderr.write(f"termfile: cannot read script: {exc}\n")
            return 1

    result = run_script(script, cwd)
    for line in result.lines:
        print(line)
    return 0 if result.ok else 2
