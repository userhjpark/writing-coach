"""Spacing hints made by code with kiwipiepy (no model call): 하고싶지만 -> 하고 싶지만."""
from test_app import send, start, texts

from coach.metrics.spacing import spacing_hints


def pairs(text):
    return [(h["original"], h["spaced"]) for h in spacing_hints(text)]


def test_a_missing_space_before_an_auxiliary_verb_is_hinted():
    assert pairs("밤새서 하고싶지만 공부할 게 많다.") == [("하고싶지만", "하고 싶지만")]


def test_missing_spaces_before_bound_nouns_are_hinted():
    found = dict(pairs("시험때문에 밤을 샜고 딱 한번 있다. 믹싱이 잘된것같아서 좋다."))
    assert found["시험때문에"] == "시험 때문에"
    assert found["한번"] == "한 번"
    assert found["잘된것같아서"] == "잘 된 것 같아서"


def test_a_word_kiwi_would_split_wrongly_is_not_hinted():
    # 밤새서 (a verb), 순수체급으로 and 5시간이라도 are not spacing mistakes
    assert pairs("나는 밤새서 순수체급으로 5시간이라도 잤다.") == []


def test_correct_spacing_gets_no_hint():
    assert pairs("오늘은 진짜 오랜만에 본가에서 녹음했다. 시험 때문에 한 번 더 했다.") == []


def test_a_long_run_of_unspaced_chat_text_is_left_alone():
    assert pairs("아니발표자료만드는데진짜너무안만들어져서현타왓음") == []


def test_at_most_three_distinct_hints_in_the_order_of_the_text():
    text = "시험때문에 한번 하고싶지만 잘된것같아서 시험때문에 못 했다."
    found = pairs(text)
    assert len(found) == 3 and len({o for o, _ in found}) == 3
    assert [o for o, _ in found] == ["시험때문에", "한번", "하고싶지만"]


def test_the_text_is_never_changed_and_lines_are_handled_apart():
    text = "하고싶지만\n한번 했다."
    before = text
    assert pairs(text) == [("하고싶지만", "하고 싶지만"), ("한번", "한 번")]
    assert text == before
    assert spacing_hints("") == [] and spacing_hints("  \n ") == []


def test_the_page_shows_spacing_hints_without_any_model():
    at = send(start(), "밤새서 하고싶지만 공부할 게 많다.")
    assert not at.exception
    assert "하고싶지만" in texts(at) and "하고 싶지만" in texts(at) and "띄어" in texts(at)
