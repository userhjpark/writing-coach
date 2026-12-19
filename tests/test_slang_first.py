"""Slang is handled first, a word already in the phrase is never offered, and the answer helps."""
import pytest
from fakes import FakeModel, Response, call

from coach.agent.levels import check_option, drop_options, hint_text, target_phrases
from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.dictionary.client import DictionaryClient
from coach.metrics.overused import find_overused


def entry(headword, pos="", kind="word"):
    return {"target_code": "1", "headword": headword, "variants": [headword], "kind": kind,
            "definition": "지어낸 뜻", "examples": ["지어낸 예문이다."], "pos": pos}


def check(headword, phrase, draft, level="어른스럽게", **kwargs):
    return check_option(entry(headword, **kwargs), level, phrase, draft, find_overused(draft))


@pytest.mark.parametrize("draft, phrase, headword", [
    ("음식이 너무 맛있어서 놀랐다.", "너무 맛있어서", "맛있다"),
    ("어제는 진짜 피곤했다.", "진짜 피곤했다", "피곤하다"),
    ("진짜 오래 기다렸다.", "진짜 오래 기다렸다", "기다리다"),
])
@pytest.mark.parametrize("level", ["일상", "어른스럽게"])
def test_a_word_already_in_the_phrase_is_never_suggested(draft, phrase, headword, level):
    assert "already in the phrase" in check(headword, phrase, draft, level)


def test_a_different_word_is_fine():
    assert check("감칠맛이 나다", "너무 맛있어서", "음식이 너무 맛있어서 놀랐다.",
                 kind="idiom") is None


DRAFT = "점심은 너무 맛있었다. 날씨도 완전 좋았다. 길은 되게 막혔다. 마지막 공연은 진짜 레전드였다."


def test_slang_phrases_come_first_within_the_limit_of_three():
    targets = target_phrases(DRAFT, find_overused(DRAFT))
    assert targets[0] == {"word": "레전드", "phrase": "진짜 레전드였다"}
    assert len(targets) == 3


def test_a_noun_can_replace_slang():
    draft = "공연은 진짜 레전드였다."
    assert check("압권", "진짜 레전드였다", draft, pos="명사") is None
    assert check("압권", "진짜 피곤했다", "어제는 진짜 피곤했다.", pos="명사")  # not elsewhere


@pytest.mark.parametrize("word, question", [
    ("레전드", "어떤 점이 그렇게 느껴졌어요?"),  # 12/19: never quote the slang back, ask in plain words
    ("개꿀", "어떤 점이 그렇게 느껴졌어요?"),
    ("킹받다", "어떤 점이 그랬어요?"),
])
def test_slang_without_a_suggestion_gets_a_question(word, question):
    assert hint_text(word) == question


def test_the_slang_question_comes_before_the_intensifier_hint():
    draft = "공연은 진짜 레전드였다."
    drops = drop_options([], draft, find_overused(draft))
    assert [d["word"] for d in drops] == ["레전드", "진짜"]
    assert {d["phrase"] for d in drops} == {"진짜 레전드였다"}


def test_no_question_once_the_slang_has_a_suggestion():
    draft = "공연은 진짜 레전드였다."
    drops = drop_options(["진짜 레전드였다"], draft, find_overused(draft))
    assert [d["word"] for d in drops] == ["진짜"]


def run(model, draft, answer=""):
    def get(url, params, timeout):
        if url.endswith("/search"):
            items = ([{"word": "압권", "sense": [{"target_code": "7"}]}]
                     if params["q"] == "압권" else [])
            return Response({"channel": {"item": items}})
        return Response({"channel": {"item": {"senseInfo": {
            "definition": "지어낸 뜻", "pos": "명사",
            "example_info": [{"example": "지어낸 예문이다."}]}}}})

    return suggestion_stage(model, DictionaryClient("k", get=get), draft, find_overused(draft),
                            answer, DecisionLog())


def test_the_model_is_asked_for_the_meaning_of_the_slang():
    model = FakeModel(
        call("search_dictionary", query="압권", kind="word", reason="뜻"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "7", "level": "어른스럽게", "replaces": "진짜 레전드였다"}]))
    result = run(model, "공연은 진짜 레전드였다.")
    assert "압권, 일품" in model.requests[0]["messages"][1]["content"]
    assert [s["headword"] for s in result["suggestions"]] == ["압권"]


def test_the_answer_is_given_as_context_for_searching():
    model = FakeModel(call("suggest_expressions", reason="없다", suggestions=[]))
    run(model, "공연은 진짜 레전드였다.", "마지막 곡에서 다 같이 따라 불렀어요.")
    system, user = model.requests[0]["messages"][:2]
    assert "마지막 곡에서 다 같이 따라 불렀어요." in user["content"]
    assert "<answer>" in system["content"] and "검색어" in system["content"]
