"""One-shot command outputs for scripting and the CLI.

These helpers format plain-text results (and optional JSON) without any
terminal dependency, so ``termfile --list`` and friends work over SSH
and inside cron jobs.
"""
from __future__ import annotations

import json

from ..core.filters import filter_hidden
from ..core.listing import list_dir
from ..core.sorting import SORT_NAME, sort_entries
from ..utils.checksum import checksum_file
from ..utils.du import du_path
from ..utils.grep import GrepOptions, grep_files
from ..utils.humanize import human_size


def list_output(
    path: str,
    show_hidden: bool = False,
    as_json: bool = False,
    sort: str = SORT_NAME,
) -> str:
    """Return a plain or JSON directory listing."""
    entries = sort_entries(filter_hidden(list_dir(path), show_hidden), sort)
    if as_json:
        payload = [
            {
                "name": e.name,
                "kind": e.kind,
                "size": e.size,
                "mtime": e.mtime,
                "is_dir": e.is_dir,
                "is_link": e.is_link,
            }
            for e in entries
        ]
        return json.dumps(payload, indent=2)
    lines = []
    for e in entries:
        suffix = "/" if e.is_dir else ("@" if e.is_link else "")
        size = "<dir>" if e.is_dir else human_size(e.size)
        lines.append(f"{size:>10}  {e.name}{suffix}")
    return "\n".join(lines) if lines else "(empty)"


def du_output(path: str, human: bool = True) -> str:
    """Return disk usage for a path."""
    total = du_path(path)
    if human:
        return f"{human_size(total)}\t{path}"
    return f"{total}\t{path}"


def checksum_output(path: str, algo: str = "sha256", as_json: bool = False) -> str:
    """Return ``<hex>  <path>`` like sha256sum, or JSON when asked."""
    digest = checksum_file(path, algo)
    if as_json:
        return json.dumps({"path": path, "algorithm": algo, "digest": digest}, indent=2)
    return f"{digest}  {path}"


def grep_output(
    pattern: str,
    path: str,
    max_results: int = 50,
    case_insensitive: bool = False,
) -> str:
    """Return grep-style matches ``path:line: content``."""
    options = GrepOptions(
        max_results=max_results,
        case_sensitive=not case_insensitive,
    )
    results = grep_files(path, pattern, options=options)
    if not results:
        return ""
    return "\n".join(
        f"{match.path}:{match.line_number}:{match.text}" for match in results
    )
