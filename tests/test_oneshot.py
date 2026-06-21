"""Tests for the one-shot command outputs used by the CLI."""
from __future__ import annotations

import json

from termfile.core.oneshot import checksum_output, du_output, grep_output, list_output


class TestListOutput:
    def test_plain_listing(self, tmp_path):
        (tmp_path / "b.txt").write_text("x")
        (tmp_path / "a.txt").write_text("x")
        sub = tmp_path / "dir"
        sub.mkdir()
        text = list_output(str(tmp_path))
        lines = text.splitlines()
        # dirs sort first (KIND_DIR), then files by name
        assert lines[0].endswith("dir/")
        assert any(line.endswith("a.txt") for line in lines)
        assert any(line.endswith("b.txt") for line in lines)

    def test_hidden_excluded_by_default(self, tmp_path):
        (tmp_path / ".secret").write_text("x")
        (tmp_path / "visible.txt").write_text("x")
        assert ".secret" not in list_output(str(tmp_path))

    def test_json_output(self, tmp_path):
        (tmp_path / "a.txt").write_text("hello")
        payload = json.loads(list_output(str(tmp_path), as_json=True))
        names = [item["name"] for item in payload]
        assert "a.txt" in names
        entry = next(item for item in payload if item["name"] == "a.txt")
        assert entry["kind"] == "file"
        assert entry["size"] == 5

    def test_empty_directory(self, tmp_path):
        assert list_output(str(tmp_path)) == "(empty)"


class TestDuOutput:
    def test_file_size(self, tmp_path):
        (tmp_path / "a.txt").write_text("hello")
        text = du_output(str(tmp_path / "a.txt"))
        assert "5" in text
        assert "a.txt" in text

    def test_directory_recursive(self, tmp_path):
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "a.txt").write_text("hello")
        text = du_output(str(tmp_path), human=False)
        total = int(text.split("\t")[0])
        assert total == 5


class TestChecksumOutput:
    def test_known_sha256(self, tmp_path):
        (tmp_path / "a.txt").write_text("hello")
        out = checksum_output(str(tmp_path / "a.txt"))
        digest = out.split("  ")[0]
        assert len(digest) == 64
        assert "a.txt" in out


class TestGrepOutput:
    def test_finds_match(self, tmp_path):
        (tmp_path / "app.log").write_text("line one\nERROR boom\nline three\n")
        out = grep_output("ERROR", str(tmp_path))
        assert "ERROR boom" in out
        assert ":2:" in out  # line number

    def test_no_match_returns_empty(self, tmp_path):
        (tmp_path / "app.log").write_text("nothing here\n")
        assert grep_output("zzz", str(tmp_path)) == ""


class TestWatchFlag:
    def test_parser_accepts_watch(self):
        from termfile.cli import build_parser

        args = build_parser().parse_args(["--watch", "2", "."])
        assert args.watch == 2

    def test_run_watch_prints_events(self, tmp_path, monkeypatch, capsys):
        from termfile.cli import _run_watch

        monkeypatch.setattr("termfile.utils.watcher.time.sleep", lambda _: None)
        (tmp_path / "first.txt").write_text("x")
        _run_watch(1, str(tmp_path))
        (tmp_path / "second.txt").write_text("y")
        code = _run_watch(1, str(tmp_path))
        assert code == 0
        captured = capsys.readouterr().out
        assert "created: second.txt" in captured or "second.txt" in captured
