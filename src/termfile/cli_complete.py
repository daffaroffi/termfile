"""Shell completion script generation.

Emits completion scripts for bash, zsh and fish that complete the
``termfile`` command line flags. The scripts are generated from the
live argparse parser so they never drift from the real CLI.
"""
from __future__ import annotations

from termfile.cli import build_parser

_FLAGS = (
    "--config", "--no-color", "--exec", "--file", "--dump-config",
    "--resume", "--list", "--json", "--all", "--du", "--checksum",
    "--grep", "--watch", "--version", "--help",
)


def _flag_names() -> list[str]:
    parser = build_parser()
    names: list[str] = []
    for action in parser._actions:
        if action.option_strings:
            names.extend(action.option_strings)
    return sorted(set(names))


def bash_completion() -> str:
    flags = " ".join(_flag_names())
    return f"""# bash completion for termfile
_termfile_complete() {{
    local cur="${{COMP_WORDS[COMP_CWORD]}}"
    if [[ "$cur" == -* ]]; then
        COMPREPLY=( $(compgen -W "{flags}" -- "$cur") )
    else
        COMPREPLY=( $(compgen -d -- "$cur") )
    fi
}}
complete -F _termfile_complete termfile
"""


def zsh_completion() -> str:
    lines = ["#compdef termfile"]
    for flag in _flag_names():
        lines.append(f"args+=( '{flag}' )")
    return "\n".join(lines) + "\n"


def fish_completion() -> str:
    lines = []
    for flag in _flag_names():
        lines.append(f"complete -c termfile -l {flag.lstrip('-').replace('-', '_')} -d 'termfile option'")
    return "\n".join(lines) + "\n"


def completion_script(shell: str) -> str:
    """Return the completion script for a shell; raises for unknown shells."""
    normalized = shell.strip().lower()
    if normalized in ("bash", "sh"):
        return bash_completion()
    if normalized == "zsh":
        return zsh_completion()
    if normalized == "fish":
        return fish_completion()
    raise ValueError(f"unsupported shell: {shell} (use bash, zsh or fish)")
