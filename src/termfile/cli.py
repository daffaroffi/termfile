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

    try:
        from .ui.app import run
    except ImportError as exc:
        sys.stderr.write(f"termfile: cannot start TUI: {exc}\n")
        return 1

    return run(start_dir=start_dir, config_path=args.config, color=not args.no_color)
