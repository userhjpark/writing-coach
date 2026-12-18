"""빼 보기: leave an intensifier out of the rewrite box, and the before -> after counts."""
import pytest

from coach.drops import MARKERS, clean, drop_word, marked_view, restore_word
from coach.metrics.counts import compare_counts
from coach.metrics.overused import find_overused

TEXT = "오늘 진짜 피곤했다. 진짜 좋았다. 진짜로 갔다."


def test_every_standalone_occurrence_is_left_out_and_marked():
    new, count = drop_word(TEXT, "진짜")
    assert count == 2 and clean(new) == "오늘 피곤했다. 좋았다. 진짜로 갔다."  # 진짜로 is not standalone
    assert MARKERS["진짜"] in new


def test_putting_it_back_restores_my_exact_words():
    new, _ = drop_word(TEXT, "진짜")
    assert restore_word(new, "진짜") == TEXT


def test_two_words_can_be_dropped_and_one_restored():
    text = "너무 진짜 피곤했다"
    a, _ = drop_word(text, "너무")
    b, _ = drop_word(a, "진짜")
    assert clean(b) == "피곤했다"
    assert clean(restore_word(b, "너무")) == "너무 피곤했다"


def test_a_word_at_the_very_end_or_inside_another_word_is_left_alone():
    assert drop_word("정말 진짜", "진짜") == ("정말 진짜", 0)
    assert drop_word("진짜야 좋다", "진짜") == ("진짜야 좋다", 0)


def test_the_marked_view_gives_the_position_of_each_left_out_spot():
    new, _ = drop_word("오늘 진짜 피곤했다. 진짜 좋았다.", "진짜")
    text, spots = marked_view(new)
    assert text == "오늘 피곤했다. 좋았다."
    assert spots == [3, 11]  # the words after them are not marked (see test_edit_marks.py)


def test_clean_removes_only_the_markers():
    assert clean("가\u200b나\u200c다\u200d라\u2060마") == "가나다라마"
    assert clean("그대로") == "그대로"


def test_counts_go_from_before_to_after_and_new_expressions_are_included():
    before = find_overused("오늘 진짜 피곤했다. 진짜 좋았다. 진짜 너무 힘들었다. 진짜 갔다.")
    after = find_overused("오늘 진짜 피곤했다. 좋았다. 너무 힘들었다. 완전 갔다.")
    rows = {r["expression"]: (r["before"], r["after"]) for r in compare_counts(before, after)}
    assert rows["진짜"] == (4, 1) and rows["너무"] == (1, 1) and rows["완전"] == (0, 1)


def test_an_expression_that_is_gone_shows_zero():
    before = find_overused("진짜 좋다. 진짜 맛있다.")
    after = find_overused("좋다. 맛있다.")
    assert {r["expression"]: r["after"] for r in compare_counts(before, after)}["진짜"] == 0
