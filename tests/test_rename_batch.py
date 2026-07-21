"""Tests for the batch rename plan builder."""
from termfile.core.errors import TermfileError
from termfile.ui.rename_batch import apply_plan, build_plan


def test_numbering_plan():
    plan = build_plan(["a.jpg", "b.jpg"], "img_{n}")
    assert [p.new for p in plan.pairs] == ["img_1", "img_2"]
    assert plan.valid


def test_numbering_with_start_and_suffix():
    plan = build_plan(["a.txt", "b.txt"], "{n}", start=10, suffix=".bak")
    assert [p.new for p in plan.pairs] == ["10.bak", "11.bak"]


def test_substitution_plan():
    plan = build_plan(["old_a.log", "old_b.log"], "s/old/new/")
    assert [p.new for p in plan.pairs] == ["new_a.log", "new_b.log"]


def test_global_substitution():
    plan = build_plan(["xx.log"], "s/x/y/g")
    assert plan.pairs[0].new == "yy.log"


def test_plain_pattern_with_prefix():
    plan = build_plan(["a.log", "b.log"], "backup", prefix="final_")
    assert [p.new for p in plan.pairs] == ["final_backup", "final_backup"]
    assert not plan.valid  # duplicates are conflicts


def test_empty_names_returns_empty_plan():
    plan = build_plan([], "{n}")
    assert plan.pairs == []


def test_collision_detected():
    plan = build_plan(["a.txt", "b.txt"], "same")
    assert not plan.valid
    assert plan.conflicts


def test_apply_plan_renames(tmp_path):
    (tmp_path / "one.txt").write_text("1")
    (tmp_path / "two.txt").write_text("2")
    plan = build_plan(["one.txt", "two.txt"], "doc_{n}")
    applied = apply_plan(plan, tmp_path)
    assert len(applied) == 2
    assert (tmp_path / "doc_1").exists()
    assert (tmp_path / "doc_2").exists()


def test_apply_invalid_plan_raises(tmp_path):
    plan = build_plan(["a.txt"], "")
    try:
        apply_plan(plan, tmp_path)
        raise AssertionError("expected TermfileError")
    except TermfileError:
        pass


def test_plan_render_contains_pairs():
    plan = build_plan(["a.txt"], "x_{n}")
    text = plan.render()
    assert "a.txt" in text
    assert "x_1" in text
