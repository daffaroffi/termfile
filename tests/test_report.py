"""Tests for directory statistics reports."""
import json

from termfile.utils.report import build_report


def test_report_counts_and_size(tmp_path):
    (tmp_path / "a.log").write_text("x" * 100)
    (tmp_path / "b.log").write_text("y" * 50)
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "c.txt").write_text("z" * 10)
    report = build_report(tmp_path)
    assert report.total_files == 3
    assert report.total_dirs == 1
    assert report.total_size == 160
    assert report.extensions["log"].count == 2
    assert report.extensions["log"].size == 150


def test_report_largest_files(tmp_path):
    (tmp_path / "big.bin").write_bytes(b"x" * 500)
    (tmp_path / "small.txt").write_text("y" * 5)
    report = build_report(tmp_path)
    assert report.largest[0][0].endswith("big.bin")
    assert report.largest[0][1] == 500


def test_report_extension_case_normalized(tmp_path):
    (tmp_path / "a.LOG").write_text("x")
    (tmp_path / "b.log").write_text("y")
    report = build_report(tmp_path)
    assert "log" in report.extensions
    assert report.extensions["log"].count == 2


def test_report_missing_root_raises(tmp_path):
    from termfile.core.errors import TermfileError

    try:
        build_report(tmp_path / "missing")
        raise AssertionError("expected TermfileError")
    except TermfileError:
        pass


def test_report_render_contains_sections(tmp_path):
    (tmp_path / "a.log").write_text("x" * 30)
    text = build_report(tmp_path).render()
    assert "Report for" in text
    assert "Largest files" in text
    assert "Top extensions" in text


def test_report_to_json_roundtrip(tmp_path):
    (tmp_path / "a.log").write_text("x")
    report = build_report(tmp_path)
    payload = json.loads(report.to_json())
    assert payload["total_files"] == 1
    assert payload["extensions"]["log"]["count"] == 1


def test_report_to_csv(tmp_path):
    (tmp_path / "a.log").write_text("x")
    csv_text = build_report(tmp_path).to_csv()
    assert csv_text.splitlines()[0] == "extension,count,size_bytes"
    assert "log,1,1" in csv_text
