"""Suggestions work on phrases, and each level has its own kind of expression."""
import json

import pytest
from fakes import FakeModel, Response, call

from coach.agent.levels import drop_options, hint_text
from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.agent.model import ModelError
from coach.agent.prompts import LEVELS
from coach.dictionary.client import DictionaryClient
from coach.metrics.overused import find_overused

DRAFT = "오늘 진짜 피곤했다. 근데 친구를 만나서 너무 좋았다."
TIRED, GOOD = "진짜 피곤했다", "너무 좋았다"
# headword -> target_code (made-up dictionary; the search kind decides word or idiom)
WORDS = {"정말": "1", "매우": "2", "기진맥진하다": "3", "녹초가 되다": "4", "그런데": "5",
         "참되다": "6", "예문 없는 말": "7", "흡족하다": "8", "가는 날이 장날": "9",
         "발이 넓다": "10"}


def get(url, params, timeout):
    q = params["q"]
    if url.endswith("/search"):
        items = [{"word": q, "sense": [{"target_code": WORDS[q]}]}] if q in WORDS else []
        return Response({"channel": {"item": items}})
    examples = [] if q == WORDS["예문 없는 말"] else [{"example": "지어낸 예문"}]
    return Response({"channel": {"item": {"senseInfo": {
        "definition": "지어낸 뜻", "example_info": examples}}}})


def search(*pairs):
    """One assistant message with several searches: (headword, kind)."""
    calls = [call("search_dictionary", query=w, kind=k, reason="확인")["tool_calls"][0]
             for w, k in pairs]
    return {"role": "assistant", "content": None, "tool_calls": calls}


def option(word, level, phrase=TIRED):
    return {"target_code": WORDS[word], "level": level, "replaces": phrase}


def suggest(*options):
    return call("suggest_expressions", suggestions=list(options), reason="뜻이 맞다")


ALL = search(("정말", "word"), ("매우", "word"), ("기진맥진하다", "word"), ("녹초가 되다", "idiom"),
             ("그런데", "word"), ("참되다", "word"), ("예문 없는 말", "idiom"), ("흡족하다", "word"),
             ("가는 날이 장날", "proverb"), ("발이 넓다", "idiom"))


def run(*replies, draft=DRAFT, log=None):
    model = FakeModel(*replies)
    result = suggestion_stage(model, DictionaryClient("k", get=get), draft, find_overused(draft),
                              "", log or DecisionLog())
    return result, model


def drops_for(draft):
    return drop_options([], draft, find_overused(draft))


def shown(result):
    return {(s["headword"], s["level"]) for s in result["suggestions"]}


def test_all_three_levels_for_one_phrase():
    result, _ = run(ALL, suggest(option("정말", "일상"), option("기진맥진하다", "어른스럽게"),
                                 option("녹초가 되다", "멋드러지게")))
    assert shown(result) == {("정말", "일상"), ("기진맥진하다", "어른스럽게"),
                             ("녹초가 되다", "멋드러지게")}
    assert {s["replaces"] for s in result["suggestions"]} == {TIRED}


@pytest.mark.parametrize("word, level, phrase", [
    ("정말", "어른스럽게", TIRED),          # plain intensifier above 일상
    ("매우", "멋드러지게", GOOD),
    ("그런데", "어른스럽게", "근데 친구를 만나서"),  # near-synonym of the same word
    ("참되다", "어른스럽게", TIRED),         # near-synonym of 진짜, although an adjective
    ("가는 날이 장날", "어른스럽게", TIRED),  # proverbs are not for 어른스럽게
    ("기진맥진하다", "멋드러지게", TIRED),    # 멋드러지게 is an idiom or proverb
    ("예문 없는 말", "멋드러지게", TIRED),    # no dictionary example
])
def test_options_that_break_a_level_rule_are_dropped(word, level, phrase):
    log = DecisionLog()
    good = option("흡족하다", "어른스럽게", GOOD)
    bad = option(word, level, phrase)
    result, _ = run(ALL, suggest(bad, good), suggest(bad, good), log=log)
    assert shown(result) == {("흡족하다", "어른스럽게")}
    assert any(e["decision"] == "rejected" for e in log.entries)


@pytest.mark.parametrize("phrase", ["진짜", "피곤했다", "어제는 진짜 힘들었다", ""])
def test_the_target_must_be_a_phrase_around_an_overused_word(phrase):
    attempt = suggest(option("기진맥진하다", "어른스럽게", phrase))
    result, _ = run(ALL, attempt, attempt)
    assert result["suggestions"] == [] and result["error"]


def test_only_casual_options_means_asking_again():
    result, model = run(ALL, suggest(option("정말", "일상")),
                        suggest(option("정말", "일상"), option("녹초가 되다", "멋드러지게")))
    assert len(model.requests) == 3
    assert shown(result) == {("정말", "일상"), ("녹초가 되다", "멋드러지게")}


def test_an_intensifier_is_never_shown_on_its_own():
    attempt = suggest(option("정말", "일상"))
    result, _ = run(ALL, attempt, attempt)
    assert result["suggestions"] == [] and result["error"]


def test_a_phrase_without_a_higher_option_is_left_out():
    attempt = suggest(option("녹초가 되다", "멋드러지게"), option("매우", "일상", GOOD))
    result, _ = run(ALL, attempt, attempt)
    assert shown(result) == {("녹초가 되다", "멋드러지게")}


def test_dropping_the_word_is_offered_by_code():
    result, _ = run(ALL, suggest(option("녹초가 되다", "멋드러지게")))
    assert result["drops"][0] == {"word": "진짜", "phrase": TIRED}
    assert [d["word"] for d in result["drops"]] == ["진짜", "너무"]


def test_the_model_is_told_the_new_strategy():
    _, model = run(ALL, suggest(option("녹초가 되다", "멋드러지게")))
    system = model.requests[0]["messages"][0]["content"]
    assert "구절" in system and "관용구" in system


def test_search_results_tell_the_model_which_levels_they_fit():
    _, model = run(ALL, suggest(option("녹초가 되다", "멋드러지게")))
    replies = [json.loads(m["content"]) for m in model.requests[1]["messages"] if m["role"] == "tool"]
    fits = {r["headword"]: r["usable_for"] for reply in replies for r in reply["results"]}
    assert fits["녹초가 되다"] == ["일상", "어른스럽게", "멋드러지게"]
    assert fits["가는 날이 장날"] == ["일상", "멋드러지게"]
    assert fits["기진맥진하다"] == ["일상", "어른스럽게"]
    assert fits["정말"] == ["일상"]
    assert fits["예문 없는 말"] == []


@pytest.mark.parametrize("level", ["일상", "어른스럽게"])
def test_an_everyday_idiom_can_be_offered_below_the_top_level(level):
    options = [option("발이 넓다", level)]
    if level == "일상":  # a phrase still needs an option above 일상
        options.append(option("흡족하다", "어른스럽게"))
    result, _ = run(ALL, suggest(*options), suggest(*options))
    assert ("발이 넓다", level) in shown(result)


def test_levels_md_is_the_reference_for_choosing_levels():
    _, model = run(ALL, suggest(option("녹초가 되다", "멋드러지게")))
    system = model.requests[0]["messages"][0]["content"]
    assert LEVELS.read_text(encoding="utf-8") in system
    assert "수준을 고르는 기준" in system
    assert "위 규칙을 따른다" not in system  # nothing overrides the reference


def test_search_closes_once_there_is_something_to_choose_above_casual():
    _, model = run(ALL, suggest(option("녹초가 되다", "멋드러지게")))
    second = model.requests[1]
    assert second["tools"] == ["suggest_expressions"]
    last = second["messages"][-1]
    assert last["role"] == "user" and "suggest_expressions" in last["content"]


def test_search_stays_open_while_nothing_fits_above_casual():
    _, model = run(search(("정말", "word")), search(("녹초가 되다", "idiom")),
                   suggest(option("녹초가 되다", "멋드러지게")))
    assert "search_dictionary" in model.requests[1]["tools"]
    assert model.requests[2]["tools"] == ["suggest_expressions"]


GROWN_UP = option("기진맥진하다", "어른스럽게")
FANCY = option("녹초가 되다", "멋드러지게")
BOTH = {("기진맥진하다", "어른스럽게"), ("녹초가 되다", "멋드러지게")}


def test_a_missing_fancy_option_is_asked_for_when_the_dictionary_has_one():
    result, model = run(ALL, suggest(GROWN_UP), suggest(GROWN_UP, FANCY))
    assert shown(result) == BOTH
    asked = model.requests[2]["messages"][-2:]
    assert any("녹초가 되다" in m["content"] and "멋드러지게" in m["content"] for m in asked)


def test_options_already_chosen_are_kept_when_only_the_new_one_is_sent():
    result, _ = run(ALL, suggest(GROWN_UP), suggest(FANCY))
    assert shown(result) == BOTH


@pytest.mark.parametrize("second_reply", [
    suggest(GROWN_UP),                              # the model says none of them fits
    suggest(),
    {"role": "assistant", "content": "없어요"},        # no tool call
    ModelError("down"),
])
def test_the_first_options_survive_if_no_fancy_one_follows(second_reply):
    result, model = run(ALL, suggest(GROWN_UP), second_reply)
    assert shown(result) == {("기진맥진하다", "어른스럽게")}
    assert result["error"] is None and len(model.requests) == 3


def test_no_extra_request_when_the_dictionary_has_no_idiom():
    result, model = run(search(("기진맥진하다", "word")), suggest(GROWN_UP), suggest(GROWN_UP))
    # round 1 search, round 2 submit: done
    assert len(model.requests) == 2 and shown(result) == {("기진맥진하다", "어른스럽게")}


@pytest.mark.parametrize("word", ["진짜", "너무", "완전", "되게"])
def test_only_intensifiers_get_the_drop_hint(word):
    assert "빼도" in hint_text(word)
    assert [d["word"] for d in drops_for(f"{word} 좋았다.")] == [word]


@pytest.mark.parametrize("draft", ["근데 비가 왔다.", "그냥 집에 갔다.", "약간 추웠다."])
def test_other_words_get_no_hint(draft):
    assert drops_for(draft) == []


def test_geot_gatda_asks_instead_of_dropping():
    (drop,) = drops_for("자리가 없을 것 같았다.")
    assert hint_text(drop["word"]) == (
        "짐작이에요, 내 마음이에요? 내 마음이면 단정해서 써 봐도 돼요.")
