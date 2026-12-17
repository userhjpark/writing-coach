"""Phrases are built only around detected expressions (user-testing feedback, item 1)."""
from fakes import FakeDictionaryHTTP, FakeModel, call

from coach.agent.levels import check_option, target_phrases
from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.dictionary.client import DictionaryClient
from coach.metrics.overused import find_overused

NOTHING = "오늘은 게 친구들이 있어서 좋았다."  # no slang, no repeat
REPEATED_NOUN = "나는 가까운 친구들이 있어서 좋다. 친구가 많아서 든든하다. 친구와 놀았다."
WITH_SLANG = "나는 진짜 가까운 친구들이 있어서 좋다. 친구가 많아서 든든하다. 친구와 놀았다."
ENTRY = {"kind": "word", "variants": ["의지하다"], "examples": ["그에게 의지하다."], "headword": "의지하다", "pos": "동사"}


def dictionary():
    return DictionaryClient("k", cache_dir=None, get=FakeDictionaryHTTP())


def pick(phrase):
    return call("suggest_expressions", reason="맞다", suggestions=[
        {"target_code": "603249", "level": "어른스럽게", "replaces": phrase}])


def test_nothing_detected_means_no_phrase_may_be_chosen():
    findings = find_overused(NOTHING)
    assert findings["items"] == []
    problem = check_option(ENTRY, "어른스럽게", "게 친구들이", NOTHING, findings)
    assert problem and "detected" in problem


def test_with_nothing_detected_the_suggestion_stage_does_not_call_the_model():
    model = FakeModel()
    log = DecisionLog()
    result = suggestion_stage(model, dictionary(), NOTHING, find_overused(NOTHING), "", log)
    assert result["suggestions"] == [] and result["error"] is None and model.requests == []
    assert any(e["decision"] == "skipped" for e in log.entries)


def test_a_repeated_noun_is_not_a_phrase_to_replace_with_a_verb():
    findings = find_overused(REPEATED_NOUN)
    assert [i["expression"] for i in findings["items"]] == ["친구"]
    assert target_phrases(REPEATED_NOUN, findings) == []
    model = FakeModel()
    result = suggestion_stage(model, dictionary(), REPEATED_NOUN, findings, "", DecisionLog())
    assert result["suggestions"] == [] and model.requests == []


def test_a_phrase_built_around_a_repeated_noun_is_refused_even_next_to_other_detections():
    findings = find_overused(WITH_SLANG)
    problem = check_option(ENTRY, "어른스럽게", "게 친구들이", WITH_SLANG, findings)
    assert problem and "overused word" in problem
    model = FakeModel(
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        pick("가까운 친구들이"), pick("가까운 친구들이"))
    log = DecisionLog()
    result = suggestion_stage(model, dictionary(), WITH_SLANG, findings, "", log)
    assert result["suggestions"] == []
    assert any(e["decision"] == "rejected" for e in log.entries)


def test_the_model_is_told_which_phrases_it_may_replace():
    findings = find_overused(WITH_SLANG)
    model = FakeModel(call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
                      pick("진짜 가까운"), pick("진짜 가까운"))
    suggestion_stage(model, dictionary(), WITH_SLANG, findings, "", DecisionLog())
    first = "\n".join(m["content"] for m in model.requests[0]["messages"] if m["content"])
    assert "진짜 가까운" in first
