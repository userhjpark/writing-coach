"""The ㅋㅋ / ㅠㅠ rule from PLAN.md. Code only; no model."""
from coach.metrics.laughter import LaughterRule


def test_casual_writing_is_left_alone():
    assert LaughterRule().decide("완전 웃겨 ㅋㅋ", "일상")["action"] == "leave"


def test_grown_up_writing_asks_once():
    result = LaughterRule().decide("발표를 망쳤다 ㅋㅋ", "어른스럽게")
    assert result["action"] == "ask_keep_or_describe"
    assert result["question"].endswith("?")


def test_fancy_writing_asks_about_the_feeling():
    result = LaughterRule().decide("그날이 그립다 ㅠㅠ", "멋드러지게")
    assert result["action"] == "ask_keep_or_describe"
    assert "ㅠㅠ" in result["question"]


def test_keep_is_remembered_for_the_session():
    rule = LaughterRule()
    rule.keep()
    assert rule.decide("또 웃겼다 ㅋㅋ ㅠㅠ", "어른스럽게")["action"] == "leave"


def test_new_session_asks_again():
    first = LaughterRule()
    first.keep()
    assert LaughterRule().decide("웃겼다 ㅋㅋ", "어른스럽게")["action"] == "ask_keep_or_describe"


def test_unknown_situation_asks_first():
    assert LaughterRule().decide("웃겼다 ㅋㅋ", None)["action"] == "ask_situation"


def test_no_marks_no_question():
    assert LaughterRule().decide("ㅋ 그렇구나 ㅠ", "어른스럽게")["action"] == "none"


def test_every_decision_has_a_reason():
    for level in (None, "일상", "어른스럽게"):
        assert LaughterRule().decide("ㅋㅋ", level)["reason"]
