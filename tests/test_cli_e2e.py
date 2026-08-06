"""End-to-end tests for the CLI entry point."""
from termfile.cli import main


def test_version_flag(capsys):
    import pytest

    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "termfile" in capsys.readouterr().out


def test_list_flag(tmp_path, capsys, monkeypatch):
    (tmp_path / "a.txt").write_text("x")
    monkeypatch.chdir(tmp_path)
    assert main(["--list"]) == 0
    assert "a.txt" in capsys.readouterr().out


def test_list_json_flag(tmp_path, capsys, monkeypatch):
    import json

    (tmp_path / "a.txt").write_text("x")
    monkeypatch.chdir(tmp_path)
    assert main(["--list", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["name"] == "a.txt"


def test_checksum_flag(tmp_path, capsys, monkeypatch):
    (tmp_path / "f.txt").write_text("hello")
    monkeypatch.chdir(tmp_path)
    assert main(["--checksum", "f.txt"]) == 0
    assert len(capsys.readouterr().out.split()[0]) == 64


def test_du_flag(tmp_path, capsys, monkeypatch):
    (tmp_path / "f.txt").write_text("12345")
    monkeypatch.chdir(tmp_path)
    assert main(["--du", "."]) == 0
    assert "5" in capsys.readouterr().out


def test_completions_flag(capsys):
    assert main(["--completions", "bash"]) == 0
    assert "complete -F" in capsys.readouterr().out


def test_exec_mode(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["--exec", ":mkdir from-cli"]) == 0
    assert (tmp_path / "from-cli").is_dir()


def test_exec_script_file(tmp_path, capsys, monkeypatch):
    script = tmp_path / "script.tf"
    script.write_text(":touch one.txt\n:echo done\n")
    monkeypatch.chdir(tmp_path)
    assert main(["--file", str(script), "--exec", ""]) == 0
    assert (tmp_path / "one.txt").exists()
    assert "done" in capsys.readouterr().out


def test_dump_config(tmp_path, capsys, monkeypatch):
    conf = tmp_path / "t.conf"
    conf.write_text("[general]\nsort_mode = size\n")
    assert main(["--config", str(conf), "--dump-config"]) == 0
    assert "sort_mode = size" in capsys.readouterr().out


def test_missing_start_dir_exits(capsys, monkeypatch):
    import pytest
    import tempfile

    monkeypatch.chdir(tempfile.mkdtemp())
    with pytest.raises(SystemExit) as excinfo:
        main(["/nonexistent-dir-xyz"])
    assert excinfo.value.code == 1
