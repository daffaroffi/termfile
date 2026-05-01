"""Unit tests for filetype detection and the internal pager."""
from termfile.ui.pager import Pager
from termfile.utils.filetype import (
    detect,
    is_archive,
    is_image,
    is_text,
    previewable,
)


def test_detect_python():
    category, mime, label = detect("app.py")
    assert category == "code"
    assert mime == "text/x-python"
    assert "Python" in label


def test_detect_unknown_extension():
    category, mime, label = detect("data.zzz")
    assert category == "unknown"
    assert "ZZZ" in label


def test_detect_dockerfile_special_case():
    category, _, label = detect("Dockerfile")
    assert category == "container"
    assert "Dockerfile" in label


def test_detect_makefile():
    category, _, _ = detect("Makefile")
    assert category == "code"


def test_is_text():
    assert is_text("notes.md")
    assert is_text("data.json")
    assert not is_text("photo.png")


def test_is_image():
    assert is_image("a.JPG")
    assert is_image("icon.svg")
    assert not is_image("a.txt")


def test_is_archive():
    assert is_archive("backup.zip")
    assert is_archive("backup.tar.gz")
    assert not is_archive("backup.txt")


def test_previewable():
    assert previewable("server.log")
    assert previewable("app.py")
    assert not previewable("image.png")


def test_pager_basic_scroll():
    pager = Pager(lines=[f"line{i}" for i in range(100)], title="big")
    assert len(pager.visible(10)) == 10
    pager.scroll_down(10)
    assert pager.top == 1
    pager.scroll_up()
    assert pager.top == 0
    pager.go_end(10)
    assert pager.top == 90
    assert pager.progress_pct(10) == 100


def test_pager_page_actions():
    pager = Pager(lines=[f"l{i}" for i in range(50)])
    pager.page_down(10)
    assert pager.top == 9
    pager.page_up(10)
    assert pager.top == 0
    pager.go_home()
    assert pager.top == 0


def test_pager_clamps_at_bottom():
    pager = Pager(lines=[f"l{i}" for i in range(5)])
    pager.scroll_down(10, amount=100)
    # fewer lines than the viewport: max scroll offset is height() = 1
    assert pager.top == 1
    pager.load([f"x{i}" for i in range(50)], title="new")
    pager.scroll_down(10, amount=100)
    assert pager.top == 40


def test_pager_search():
    pager = Pager(lines=["alpha", "beta", "gamma", "Beta"])
    index = pager.search("beta")
    assert index == 1
    assert pager.top == 0
    assert pager.search("not-present") is None


def test_pager_load_resets_position():
    pager = Pager(lines=["a"] * 50)
    pager.scroll_down(10, amount=20)
    pager.load(["b", "c"])
    assert pager.top == 0
