"""Unit tests for filename search and content grep."""
from termfile.utils.grep import GrepOptions, grep_files
from termfile.utils.search import SearchOptions, find_files, search_breadth_first


def _tree(tmp_path):
    (tmp_path / "report.txt").write_text("the quick brown fox")
    sub = tmp_path / "logs"
    sub.mkdir()
    (sub / "error.log").write_text("ERROR: disk full\nretry later\n")
    (sub / "error.log.1").write_text("ERROR: old\n")
    (tmp_path / ".hidden.txt").write_text("secret")
    return sub


def test_find_files_by_substring(tmp_path):
    _tree(tmp_path)
    found = {p.name for p in find_files(tmp_path, "error")}
    assert found == {"error.log", "error.log.1"}


def test_find_files_respects_hidden(tmp_path):
    _tree(tmp_path)
    assert len(find_files(tmp_path, "hidden")) == 0
    opts = SearchOptions(include_hidden=True)
    assert len(find_files(tmp_path, "hidden", opts)) == 1


def test_find_dirs_only(tmp_path):
    sub = _tree(tmp_path)
    found = find_files(tmp_path, "logs", SearchOptions(dirs_only=True))
    assert found == [sub]


def test_find_regex(tmp_path):
    _tree(tmp_path)
    found = find_files(tmp_path, r"error\.log\.[0-9]+", SearchOptions(regex=True))
    assert [p.name for p in found] == ["error.log.1"]


def test_find_max_results(tmp_path):
    for i in range(20):
        (tmp_path / f"file{i}.txt").write_text("x")
    found = find_files(tmp_path, "file", SearchOptions(max_results=5))
    assert len(found) == 5


def test_find_case_insensitive_by_default(tmp_path):
    _tree(tmp_path)
    assert len(find_files(tmp_path, "REPORT")) == 1


def test_breadth_first_returns_shallow_first(tmp_path):
    _tree(tmp_path)
    (tmp_path / "deep" / "nest").mkdir(parents=True)
    (tmp_path / "deep" / "nest" / "error.txt").write_text("x")
    results = search_breadth_first(tmp_path, "error")
    names = [p.name for p in results]
    assert names.index("error.log") < names.index("error.txt")


def test_grep_finds_lines(tmp_path):
    _tree(tmp_path)
    matches = grep_files(tmp_path, "disk full")
    assert len(matches) == 1
    assert matches[0].line_number == 1
    assert "disk full" in matches[0].text


def test_grep_with_filename_pattern(tmp_path):
    _tree(tmp_path)
    matches = grep_files(tmp_path, "ERROR", pattern="*.log")
    names = {m.path.name for m in matches}
    assert names == {"error.log"}
    assert "error.log.1" not in names


def test_grep_case_insensitive_default(tmp_path):
    _tree(tmp_path)
    assert len(grep_files(tmp_path, "error: disk")) == 1


def test_grep_max_results(tmp_path):
    for i in range(10):
        (tmp_path / f"f{i}.txt").write_text("needle\n" * 10)
    matches = grep_files(tmp_path, "needle", options=GrepOptions(max_results=3))
    assert len(matches) == 3


def test_grep_skips_binary(tmp_path):
    (tmp_path / "blob.bin").write_bytes(b"\x00\x01needle\x00")
    assert grep_files(tmp_path, "needle") == []
