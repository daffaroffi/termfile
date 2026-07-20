"""Tests for shell completion script generation."""
import pytest

from termfile.cli_complete import (
    bash_completion,
    completion_script,
    fish_completion,
    zsh_completion,
)


def test_bash_contains_flags_and_complete():
    script = bash_completion()
    assert "complete -F _termfile_complete termfile" in script
    assert "--exec" in script
    assert "--version" in script


def test_zsh_starts_with_compdef():
    script = zsh_completion()
    assert script.startswith("#compdef termfile")
    assert "--list" in script


def test_fish_contains_complete_lines():
    script = fish_completion()
    assert "complete -c termfile" in script
    assert "-l du" in script


def test_completion_script_dispatch():
    assert "complete -F" in completion_script("bash")
    assert "#compdef" in completion_script("zsh")
    assert "complete -c" in completion_script("fish")
    assert "complete -F" in completion_script("sh")


def test_unsupported_shell_raises():
    with pytest.raises(ValueError):
        completion_script("tcsh")
