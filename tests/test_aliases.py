"""Tests for command alias expansion."""
from __future__ import annotations

import configparser

from termfile.config.aliases import Aliases


def test_expand_simple():
    aliases = Aliases()
    aliases.add("rm", "trash")
    assert aliases.expand("rm file.txt") == "trash file.txt"


def test_expand_quoted_args():
    aliases = Aliases()
    aliases.add("mv", "move")
    assert aliases.expand('mv "a b.txt" dest/') == 'move "a b.txt" dest/'


def test_unknown_alias_unchanged():
    aliases = Aliases()
    assert aliases.expand("ls -la") == "ls -la"


def test_empty_line():
    aliases = Aliases()
    assert aliases.expand("") == ""


def test_alias_of_alias_single_expansion():
    aliases = Aliases()
    aliases.add("t", "trash")
    aliases.add("d", "t")
    # only the first token is expanded once; 'd' expands to 't'
    assert aliases.expand("d x") == "t x"


def test_from_ini_section():
    parser = configparser.ConfigParser()
    parser.read_string("[aliases]\nrm = trash\nll = ls\n")
    aliases = Aliases()
    aliases.from_ini_section(parser["aliases"])
    assert aliases.expand("rm -r x") == "trash -r x"


def test_to_ini_roundtrip():
    aliases = Aliases()
    aliases.add("rm", "trash")
    parser = configparser.ConfigParser()
    parser.read_string(aliases.to_ini())
    reloaded = Aliases()
    reloaded.from_ini_section(parser["aliases"])
    assert reloaded.entries == aliases.entries
