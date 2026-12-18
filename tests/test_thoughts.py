"""'코치의 생각': the reasons behind each step are shown on the page, not only in the log."""
from fakes import call
from test_app import DRAFT, fake_services, send, start, texts

from coach.thoughts import coach_thoughts


def entry(step, decision, reason, **detail):
    return {"time": "t", "step": step, "decision": decision, "reason": reason, **detail}


def test_each_step_with_a_model_reason_becomes_one_line():
    lines = coach_thoughts([
        entry("find_overused", "detected", "코드가 찾았다"),
        entry("ask_question", "asked", "이유가 없다"),
        entry("choose_action", "ask", "이유가 없다"),
        entry("search_dictionary", "searched", "뜻을 확인한다", query="피곤하다"),
        entry("suggest_expressions", "suggested", "뜻이 맞다"),
        entry("judge_sentence", "awkward", "주어와 끝이 맞지 않는다"),
    ])
    assert [line["reason"] for line in lines] == [
        "이유가 없다", "뜻을 확인한다", "뜻이 맞다", "주어와 끝이 맞지 않는다"]
    assert all(line["label"] for line in lines)
    assert "피곤하다" in lines[1]["label"]  # which word was looked up


def test_the_first_action_is_named_in_plain_korean():
    labels = {action: coach_thoughts([entry("choose_action", action, "이유")])[0]["label"]
              for action in ("ask", "suggest", "pass")}
    assert len(set(labels.values())) == 3
    assert "질문" in labels["ask"] and "표현" in labels["suggest"] and "넘" in labels["pass"]


def test_rejected_steps_and_code_reasons_in_english_are_left_out():
    assert coach_thoughts([
        entry("search_dictionary", "rejected", "그 말 자체는 검색하지 않는다"),
        entry("choose_action", "ask", "The model gave no usable choice, so the default is to ask."),
        entry("choose_action", "ask", "(reason withheld by the guard)"),
        entry("suggest_expressions", "left out", "A phrase had only a 일상 option."),
    ]) == []


def test_a_long_reason_is_cut_short():
    (line,) = coach_thoughts([entry("choose_action", "ask", "이유 " * 100)])
    assert len(line["reason"]) <= 150


def test_the_page_shows_the_thoughts_of_the_whole_flow(tmp_path):
    services = fake_services(
        tmp_path,
        call("ask_question", question="무엇이 가장 힘들었나요?", reason="이유가 없다"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="관용구를 확인한다"),
        call("suggest_expressions", reason="뜻이 맞는 것만 골랐다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게",
             "replaces": "진짜 아무것도 하기 싫었다"}]),
        call("report_judgements", results=[
            {"number": 1, "natural": True, "reason": "읽기에 걸리는 곳이 없다."}]),
    )
    at = send(start(services))
    assert "코치의 생각" in [s.value for s in at.subheader]
    assert "이유가 없다" in texts(at)  # visible without opening the log

    at.button(key="suggest").click().run()
    assert "관용구를 확인한다" in texts(at) and "뜻이 맞는 것만 골랐다" in texts(at)

    at.text_area(key="revised_input").input(DRAFT.replace("진짜 아무것도 하기 싫었다.", "내 친구는 발이 넓다."))
    at.button(key="judge").click().run()
    assert "읽기에 걸리는 곳이 없다." in texts(at)
    assert not at.exception


def test_no_thoughts_heading_before_anything_was_decided():
    at = start()
    assert "코치의 생각" not in [s.value for s in at.subheader]
