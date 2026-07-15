"""Unit tests for configuration, bookmarks and history."""
import json

from termfile.config.bookmarks import Bookmarks
from termfile.config.history import NavHistory
from termfile.config.loader import load_settings


def test_load_defaults_without_files(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    settings = load_settings()
    assert settings.sort_mode == "name"
    assert settings.show_hidden is False
    assert settings.confirm_delete is True


def test_load_from_explicit_file(tmp_path):
    conf = tmp_path / "custom.conf"
    conf.write_text(
        "[general]\n"
        "show_hidden = true\n"
        "sort_mode = size\n"
        "preview_max_bytes = 8192\n"
    )
    settings = load_settings(explicit_path=conf)
    assert settings.show_hidden is True
    assert settings.sort_mode == "size"
    assert settings.preview_max_bytes == 8192


def test_env_overrides_file(tmp_path):
    conf = tmp_path / "custom.conf"
    conf.write_text("[general]\nshow_hidden = false\n")
    settings = load_settings(
        explicit_path=conf,
        env={"TERMFILE_SHOW_HIDDEN": "true", "PATH": "/usr/bin"},
    )
    assert settings.show_hidden is True


def test_bookmarks_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    first = tmp_path / "one"
    second = tmp_path / "two"
    store = Bookmarks().load()
    assert store.add(first) is True
    assert store.add(first) is False  # duplicate
    assert store.add(second) is True
    assert store.contains(first)

    reloaded = Bookmarks().load()
    assert reloaded.list() == [str(first), str(second)]
    assert reloaded.remove(first) is True
    assert not reloaded.contains(first)


def test_bookmarks_ignores_bad_json(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    path = tmp_path / "data" / "termfile" / "bookmarks.json"
    path.parent.mkdir(parents=True)
    path.write_text("not json{")
    import pytest

    from termfile.core.errors import ConfigError

    with pytest.raises(ConfigError):
        Bookmarks(path).load()


def test_bookmarks_skips_non_strings(tmp_path):
    path = tmp_path / "b.json"
    path.write_text(json.dumps(["/a", 42, None]))
    store = Bookmarks(path).load()
    assert store.list() == ["/a"]


def test_nav_history_basic():
    h = NavHistory("/a")
    h.visit("/b")
    h.visit("/c")
    assert h.current() == "/c"
    assert h.back() == "/b"
    assert h.back() == "/a"
    assert h.back() is None  # at the start
    assert h.forward() == "/b"
    assert h.forward() == "/c"


def test_nav_history_visit_clears_forward():
    h = NavHistory("/a")
    h.visit("/b")
    h.visit("/c")
    h.back()
    assert h.can_go_forward()
    h.visit("/d")  # new branch clears forward stack
    assert not h.can_go_forward()
    assert h.current() == "/d"


def test_nav_history_duplicate_visit_ignored():
    h = NavHistory("/a")
    h.visit("/a")
    assert len(h._back) == 1  # no duplicate push


def test_invalid_sort_mode_rejected(tmp_path):
    import pytest

    from termfile.core.errors import ConfigError

    conf = tmp_path / "bad.conf"
    conf.write_text("[general]\nsort_mode = nonsense\n")
    with pytest.raises(ConfigError):
        load_settings(explicit_path=conf)


def test_invalid_preview_ratio_rejected(tmp_path):
    import pytest

    from termfile.core.errors import ConfigError

    conf = tmp_path / "bad.conf"
    conf.write_text("[general]\npreview_ratio = 1.7\n")
    with pytest.raises(ConfigError):
        load_settings(explicit_path=conf)


def test_invalid_int_rejected(tmp_path):
    import pytest

    from termfile.core.errors import ConfigError

    conf = tmp_path / "bad.conf"
    conf.write_text("[general]\npreview_max_bytes = many\n")
    with pytest.raises(ConfigError):
        load_settings(explicit_path=conf)
