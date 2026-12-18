"""User-testing fix 4: the situation I choose decides which suggestions come first and which are 과할 수 있어요."""
import json
import re

from fakes import call
from test_app import fake_services, send, start

from coach.situation import OVER, order_options

A = {"headword": "발이 넓다", "level": "어른스럽게"}
B = {"headword": "가는 날이 장날", "level": "멋드러지게"}
C = {"headword": "친하다", "level": "일상"}


def test_the_options_that_fit_come_first_and_higher_ones_are_marked():
    assert order_options([C, A, B], "일상") == [(C, False), (A, True), (B, True)]
    assert order_options([C, A, B], "어른스럽게") == [(A, False), (C, False), (B, True)]
    assert order_options([C, A, B], "멋드러지게") == [(B, False), (A, False), (C, False)]


def test_with_no_situation_the_order_is_by_level_and_nothing_is_marked():
    assert order_options([B, C, A], None) == [(C, False), (A, False), (B, False)]


def two_searches():
    tools = [{"id": "s1", "type": "function", "function": {"name": "search_dictionary", "arguments": json.dumps(
        {"query": "발이 넓다", "kind": "idiom", "reason": "확인"}, ensure_ascii=False)}},
             {"id": "s2", "type": "function", "function": {"name": "search_dictionary", "arguments": json.dumps(
                 {"query": "눈엣가시", "kind": "word", "reason": "확인"}, ensure_ascii=False)}}]
    return {"role": "assistant", "content": None, "tool_calls": tools}


def page(tmp_path, situation, high="어른스럽게"):
    """One phrase with a 일상 option (눈엣가시) and a higher one (발이 넓다)."""
    phrase = "진짜 아무것도 하기 싫었다"
    services = fake_services(
        tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"), two_searches(),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "311", "level": "일상", "replaces": phrase},
            {"target_code": "603249", "level": high, "replaces": phrase}]))
    at = send(start(services))
    if situation:
        at.radio(key="level").set_value(situation).run()
    at.button(key="suggest").click().run()
    assert not at.exception
    return at


def headings(at):
    return [m.value for m in at.markdown if re.fullmatch(r"\*\*[^*]+\*\*", m.value)]  # the bold expression line of a note


def over_marks(at):
    return [c.value for c in at.caption if OVER in c.value]


def test_a_daily_situation_keeps_the_daily_option_first_and_marks_the_higher_one(tmp_path):
    at = page(tmp_path, "일상")
    assert "눈엣" in headings(at)[0] and "발이 넓다" in headings(at)[1]
    assert len(over_marks(at)) == 1


def test_a_grown_up_situation_puts_that_level_first_and_marks_nothing(tmp_path):
    at = page(tmp_path, "어른스럽게")
    assert "발이 넓다" in headings(at)[0] and "눈엣" in headings(at)[1]
    assert over_marks(at) == []


def test_a_literary_option_is_marked_in_a_grown_up_situation(tmp_path):
    at = page(tmp_path, "어른스럽게", high="멋드러지게")
    assert "눈엣" in headings(at)[0] and len(over_marks(at)) == 1


def test_without_a_situation_the_order_is_by_level_and_nothing_is_marked(tmp_path):
    at = page(tmp_path, None)
    assert "눈엣" in headings(at)[0] and over_marks(at) == []


def test_changing_the_situation_reorders_without_asking_the_model_again(tmp_path):
    at = page(tmp_path, "어른스럽게")
    calls_before = len(at.session_state["services"].model.requests)
    at.radio(key="level").set_value("일상").run()
    assert len(at.session_state["services"].model.requests) == calls_before
    assert "눈엣" in headings(at)[0] and len(over_marks(at)) == 1
