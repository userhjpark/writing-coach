"""Bug in real use: 11 good dictionary searches, but no suggestions and no message.

The stage must close search once candidates exist, force the choice within the per-click cap,
and, if it still ends without suggestions, say so clearly and log why."""
from fakes import FakeModel, Response, call
from test_app import fake_services, send, start

from coach.agent.log import DecisionLog
from coach.agent.loop import NO_PICK, suggestion_stage
from coach.dictionary.client import DictionaryClient
from coach.metrics.overused import find_overused

DRAFT = "요즘은 진짜 음악에 빠져 산다. 진짜 좋은 노래를 많이 듣는다."
WORDS = {"탐닉하다": "1", "심취하다": "2", "감상하다": "3"}
MESSAGE = "이번엔 추천을 고르지 못했어요"


def get(url, params, timeout):
    q = params["q"]
    if url.endswith("/search"):
        items = [{"word": q, "sense": [{"target_code": WORDS[q]}]}] if q in WORDS else []
        return Response({"channel": {"item": items}})
    return Response({"channel": {"item": {"senseInfo": {
        "definition": "뜻", "example_info": [{"example": "지어낸 예문이다."}]}}}})


def searches(*words):
    return {"role": "assistant", "content": None, "tool_calls": [
        call("search_dictionary", query=w, kind="word", reason="확인")["tool_calls"][0] for w in words]}


ELEVEN = searches(*WORDS, *[f"없는말{i}" for i in range(8)])
TEXT_ONLY = {"role": "assistant", "content": "탐닉하다가 좋겠어요."}


def run(*replies):
    model, log = FakeModel(*replies), DecisionLog()
    result = suggestion_stage(model, DictionaryClient("k", get=get), DRAFT, find_overused(DRAFT), "", log)
    return result, model, log


def test_the_message_is_the_one_i_asked_for():
    assert MESSAGE in NO_PICK


def test_search_is_closed_and_the_choice_is_forced_once_candidates_exist():
    result, model, _ = run(ELEVEN, TEXT_ONLY, TEXT_ONLY)
    assert [r["tools"] for r in model.requests] == [
        ["search_dictionary", "suggest_expressions"], ["suggest_expressions"], ["suggest_expressions"]]
    forced = "\n".join(str(m["content"]) for m in model.requests[1]["messages"])
    assert "target_code" in forced and "탐닉하다" in forced  # the only codes it may submit
    assert len(model.requests) <= 3  # the per-click cap


def test_a_model_that_only_searches_never_gets_search_again_after_candidates_exist():
    result, model, _ = run(ELEVEN, searches("탐닉하다"), searches("심취하다"))
    assert all(r["tools"] == ["suggest_expressions"] for r in model.requests[1:])


def test_never_choosing_ends_with_the_clear_message_and_a_logged_reason():
    result, _, log = run(ELEVEN, TEXT_ONLY, TEXT_ONLY)
    assert result["suggestions"] == [] and MESSAGE in result["error"]
    gave_up = next(e for e in log.entries if e["decision"] == "gave up")
    assert "usable" in gave_up["reason"] and "3" in gave_up["reason"]


def test_an_empty_choice_is_not_silent_any_more():
    result, _, log = run(ELEVEN, call("suggest_expressions", reason="없다", suggestions=[]))
    assert result["suggestions"] == [] and MESSAGE in result["error"]
    assert any(e["decision"] == "no suggestions" and e["reason"] for e in log.entries)
    assert result["drops"]  # the code's hints are still there


def test_a_choice_with_only_everyday_options_is_not_silent_either():
    only_daily = call("suggest_expressions", reason="맞다", suggestions=[
        {"target_code": "3", "level": "일상", "replaces": "진짜 좋은"}])
    result, _, log = run(ELEVEN, only_daily, only_daily)  # refused each time, so the rounds run out
    assert result["suggestions"] == [] and MESSAGE in result["error"]
    assert any(e["decision"] == "rejected" for e in log.entries)
    assert any(e["decision"] == "gave up" for e in log.entries)


def test_a_good_choice_still_works_and_has_no_error():
    good = call("suggest_expressions", reason="맞다", suggestions=[
        {"target_code": "1", "level": "어른스럽게", "replaces": "진짜 좋은"}])
    result, _, _ = run(ELEVEN, good)
    assert [s["headword"] for s in result["suggestions"]] == ["탐닉하다"] and result["error"] is None


def test_the_page_shows_the_message_and_keeps_the_button_usable(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="무엇이 좋았나요?", reason="근거"),
        searches("발이 넓다"),
        call("suggest_expressions", reason="없다", suggestions=[]))
    at = send(start(services), "오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다.")
    at.button(key="suggest").click().run()
    assert not at.exception
    assert any(MESSAGE in e.value for e in at.error)
    assert at.button(key="suggest").label == "표현 추천 받기" and not at.button(key="suggest").disabled
