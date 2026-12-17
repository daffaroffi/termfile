"""The completion flags must match the flags the CLI parser accepts."""
from termfile.cli import build_parser
from termfile.cli_complete import _FLAGS


def test_every_completion_flag_exists_on_the_parser():
    parser = build_parser()
    known = {opt for action in parser._actions for opt in action.option_strings}
    for flag in _FLAGS:
        assert flag in known, f"{flag} is not a parser flag"


def test_completion_flags_cover_checksum_json_and_exec():
    assert {"--checksum", "--json", "--exec", "--file"} <= set(_FLAGS)
