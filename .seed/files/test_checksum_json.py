"""--json output for --checksum: helper payload and CLI wiring."""
import json

from termfile.core.oneshot import checksum_output


def test_checksum_output_json_payload(tmp_path):
    target = tmp_path / "a.txt"
    target.write_text("hello")
    payload = json.loads(checksum_output(str(target), as_json=True))
    assert payload["path"] == str(target)
    assert payload["algorithm"] == "sha256"
    assert len(payload["digest"]) == 64


def test_checksum_output_plain_matches_json_digest(tmp_path):
    target = tmp_path / "a.txt"
    target.write_text("hello")
    plain = checksum_output(str(target))
    digest = plain.split("  ")[0]
    assert plain.endswith(f"  {target}")
    assert digest == json.loads(checksum_output(str(target), as_json=True))["digest"]


def test_cli_accepts_checksum_with_json(tmp_path):
    from termfile.cli import build_parser

    target = tmp_path / "a.txt"
    args = build_parser().parse_args(["--checksum", str(target), "--json"])
    assert args.checksum == str(target)
    assert args.json is True
