"""Reproduces the 12/11 app failure: a text with six overused expressions. Fake model only."""
import pytest
from fakes import FakeModel, Response, call

from coach.agent.levels import target_phrases
from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.agent.model import ModelClient
from coach.dictionary.client import DictionaryClient
from coach.metrics.overused import find_overused

# Made up for the test.
DRAFT = ("오늘 맛집에 갔는데 진짜 오래 기다렸다. 근데 음식이 너무 맛있어서 다 괜찮아졌다. "
         "후식은 레전드였다. 쿠폰까지 받아서 개꿀이었다. 또 올 것 같다.")
FINDINGS = find_overused(DRAFT)
WORDS = {"학수고대하다": "1", "감칠맛이 나다": "2", "그런데": "3"}


class Dictionary:
    def __init__(self):
        self.queries = []

    def get(self, url, params, timeout):
        q = params["q"]
        if url.endswith("/search"):
            self.queries.append(q)
            items = [{"word": q, "sense": [{"target_code": WORDS[q]}]}] if q in WORDS else []
            return Response({"channel": {"item": items}})
        return Response({"channel": {"item": {"senseInfo": {
            "definition": "지어낸 뜻", "example_info": [{"example": "지어낸 예문"}]}}}})


def searches(*pairs):
    calls = [call("search_dictionary", query=q, kind=k, reason="확인")["tool_calls"][0]
             for q, k in pairs]
    return {"role": "assistant", "content": None, "tool_calls": calls}


def suggest(*options):
    return call("suggest_expressions", reason="뜻이 맞다", suggestions=[
        {"target_code": c, "level": level, "replaces": p} for c, level, p in options])


def run(*replies, draft=DRAFT, log=None):
    dictionary, model = Dictionary(), FakeModel(*replies)
    result = suggestion_stage(model, DictionaryClient("k", get=dictionary.get), draft,
                              find_overused(draft), "", log or DecisionLog())
    return result, model, dictionary


GOOD_SEARCH = searches(("학수고대하다", "word"), ("감칠맛이 나다", "idiom"), ("그런데", "word"))
WAIT, TASTY = "진짜 오래 기다렸다", "너무 맛있어서"


def test_the_text_has_six_overused_expressions():
    assert len(FINDINGS["items"]) == 6


def test_content_phrases_come_first_and_function_words_are_not_targets():
    targets = target_phrases(DRAFT, FINDINGS)
    assert [t["word"] for t in targets[:2]] == ["진짜", "너무"]
    assert targets[0]["phrase"].startswith("진짜 오래")
    assert targets[1]["phrase"] == TASTY
    assert len(targets) <= 3
    assert not {"근데", "것 같다"} & {t["word"] for t in targets}


def test_the_model_is_given_phrases_to_search_for():
    _, model, _ = run(GOOD_SEARCH, suggest(("1", "어른스럽게", WAIT)),
                      suggest(("1", "어른스럽게", WAIT)))
    request = model.requests[0]["messages"][1]["content"]
    assert "바꿀 구절" in request and TASTY in request


def test_searching_an_overused_word_itself_is_refused_before_the_dictionary():
    log = DecisionLog()
    words = searches(("진짜", "word"), ("레전드", "word"), ("근데", "word"), ("것 같다", "idiom"))
    _, model, dictionary = run(words, GOOD_SEARCH, suggest(("2", "멋드러지게", TASTY)), log=log)
    assert not {"진짜", "레전드", "근데", "것 같다"} & set(dictionary.queries)
    assert "search_dictionary" in model.requests[1]["tools"]  # it can still search properly
    assert any("뜻" in m["content"] for m in model.requests[1]["messages"] if m["role"] == "tool")


def test_phrases_without_a_higher_option_are_dropped_and_the_rest_kept_at_once():
    mixed = suggest(("2", "멋드러지게", TASTY), ("3", "일상", "근데 음식이"),
                    ("3", "어른스럽게", "근데 음식이"), ("999", "어른스럽게", "또 올 것 같다"))
    result, model, _ = run(GOOD_SEARCH, mixed)
    assert len(model.requests) == 2  # one search, one submission: nothing is sent back
    assert [(s["headword"], s["replaces"]) for s in result["suggestions"]] == [
        ("감칠맛이 나다", TASTY)]
    assert result["error"] is None
    hinted = {d["word"] for d in result["drops"]}
    assert "것 같다" in hinted and "근데" not in hinted


def test_function_words_alone_cost_no_model_call():
    result, model, _ = run(draft="근데 비가 올 것 같다.")
    assert model.requests == [] and result["error"] is None
    assert {d["word"] for d in result["drops"]} == {"것 같다"}


def test_hints_are_still_given_when_the_model_fails():
    useless = suggest(("999", "어른스럽게", WAIT))
    result, _, _ = run(GOOD_SEARCH, useless, useless)
    assert result["error"] and "것 같다" in {d["word"] for d in result["drops"]}


def test_the_model_is_told_which_codes_it_can_choose():
    _, model, _ = run(GOOD_SEARCH, suggest(("2", "멋드러지게", TASTY)))
    last = model.requests[1]["messages"][-1]["content"]
    assert "감칠맛이 나다" in last and "2" in last


@pytest.mark.parametrize("status", [200, 429])
def test_one_click_never_sends_more_than_three_requests(status):
    sent = []
    text_only = {"choices": [{"message": {"role": "assistant", "content": "?"}}]}

    def post(url, headers, json, timeout):
        sent.append(1)
        # With 429, every other request fails and is retried.
        if status == 429 and len(sent) % 2:
            return Response({}, 429)
        return Response(text_only)

    model = ModelClient("k", "v/m:free", post=post, sleep=lambda s: None)
    for click in (1, 2):
        suggestion_stage(model, DictionaryClient("k", get=Dictionary().get), DRAFT, FINDINGS, "",
                         DecisionLog())
        assert len(sent) <= 3 * click
    assert len(sent) == 6
