"""One expression per phrase, helpful examples first, and rewriting from my own sentence."""
import json

import pytest
from fakes import FakeModel, Response, call

from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.dictionary.client import DictionaryClient
from coach.dictionary.parse import examples_for_display
from coach.metrics.morph import sentence_containing
from coach.metrics.overused import find_overused
from coach.tools.judge_sentence import judge_sentence

DRAFT = "점심에 간 식당은 음식이 너무 맛있어서 놀랐다.  저녁 공연은 진짜 좋았다!\n또 가고 싶다"
TASTY, GOOD = "너무 맛있어서", "진짜 좋았다"
WORDS = {"훌륭하다": "1", "감미롭다": "2"}
ENTRY = {"target_code": "1", "headword": "훌륭하다", "variants": ["훌륭하다"],
         "definition": "지어낸 뜻", "examples": [], "replaces": GOOD}


def get(url, params, timeout):
    q = params["q"]
    if url.endswith("/search"):
        items = [{"word": q, "sense": [{"target_code": WORDS[q]}]}] if q in WORDS else []
        return Response({"channel": {"item": items}})
    return Response({"channel": {"item": {"senseInfo": {
        "definition": "지어낸 뜻", "example_info": [{"example": "지어낸 예문이다."}]}}}})


def search():
    calls = [call("search_dictionary", query=w, kind="word", reason="확인")["tool_calls"][0]
             for w in WORDS]
    return {"role": "assistant", "content": None, "tool_calls": calls}


def suggest(*pairs):
    return call("suggest_expressions", reason="맞다", suggestions=[
        {"target_code": WORDS[w], "level": "어른스럽게", "replaces": p} for w, p in pairs])


def run(*replies, taken=None, log=None):
    model = FakeModel(*replies)
    result = suggestion_stage(model, DictionaryClient("k", get=get), DRAFT, find_overused(DRAFT),
                              "", log or DecisionLog(), taken)
    return result, model


def pairs(result):
    return [(s["headword"], s["replaces"]) for s in result["suggestions"]]


def test_the_same_expression_is_never_given_to_two_phrases():
    log = DecisionLog()
    result, _ = run(search(), suggest(("훌륭하다", GOOD), ("훌륭하다", TASTY), ("감미롭다", TASTY)),
                    log=log)
    assert sorted(pairs(result)) == [("감미롭다", TASTY), ("훌륭하다", GOOD)]
    assert any("another phrase" in e["reason"] for e in log.entries)


def test_it_is_remembered_for_the_whole_session():
    taken = {}
    run(search(), suggest(("훌륭하다", GOOD)), taken=taken)
    again = suggest(("훌륭하다", TASTY), ("감미롭다", TASTY))
    result, _ = run(search(), again, taken=taken)
    assert pairs(result) == [("감미롭다", TASTY)]


def test_the_same_phrase_can_get_its_expression_again():
    taken = {}
    run(search(), suggest(("훌륭하다", GOOD)), taken=taken)
    result, _ = run(search(), suggest(("훌륭하다", GOOD)), taken=taken)
    assert pairs(result) == [("훌륭하다", GOOD)]


def test_the_model_is_told_to_match_each_phrase():
    _, model = run(search(), suggest(("감미롭다", TASTY)))
    system = model.requests[0]["messages"][0]["content"]
    assert "그 구절의 뜻" in system and "같은 표현" in system


def test_full_sentence_examples_come_first():
    examples = ["{훌륭한} 작품.", "솜씨가 {훌륭하다}.", "{훌륭한} 인물.",
                "그는 어려운 형편에서도 아이들을 {훌륭하게} 키워 냈다."]
    assert examples_for_display(examples) == [
        "그는 어려운 형편에서도 아이들을 {훌륭하게} 키워 냈다.", "솜씨가 {훌륭하다}.",
        "{훌륭한} 작품.", "{훌륭한} 인물."]
    assert examples[0] == "{훌륭한} 작품."  # the stored order is untouched


@pytest.mark.parametrize("phrase, sentence", [
    (TASTY, "점심에 간 식당은 음식이 너무 맛있어서 놀랐다."),
    (GOOD, "저녁 공연은 진짜 좋았다!"),
    ("또 가고", "또 가고 싶다"),
])
def test_my_sentence_is_found_exactly_as_written(phrase, sentence):
    assert sentence_containing(DRAFT, phrase) == sentence


def test_a_missing_phrase_gives_nothing():
    assert sentence_containing(DRAFT, "없는 말") == ""


@pytest.mark.parametrize("revised", ["저녁 공연은 진짜 좋았다!", "  저녁 공연은  진짜 좋았다! "])
def test_an_unchanged_sentence_is_not_sent_to_the_model(revised):
    model, log = FakeModel(), DecisionLog()
    result = judge_sentence(model, DRAFT, revised, ENTRY, log)
    assert model.requests == []
    assert result["unchanged"] and result["error"] is None and result["natural"] is None
    assert "아직" in result["reason"]
    assert log.entries[-1]["reason"]


def test_a_changed_sentence_is_judged():
    model = FakeModel(call("report_judgement", natural=True, reason="자연스러워요."))
    result = judge_sentence(model, DRAFT, "저녁 공연은 훌륭했다!", ENTRY, DecisionLog())
    assert len(model.requests) == 1 and not result.get("unchanged")
    assert json.dumps(result)
