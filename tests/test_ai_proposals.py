"""User-testing fix 6: at 문학처럼 the agent may add 1-2 literary fragments of its own, labelled
"AI 제안 (사전에 없는 표현)": fragments only, never a sentence, kept out of R1, with the agent's reason logged."""
import json
import sys
from pathlib import Path

from fakes import FakeModel, Response, call
from test_app import fake_services, send, start, texts

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_r1 import check_r1  # noqa: E402

from coach.agent import prompts
from coach.agent.guard import check_proposal
from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.dictionary.client import DictionaryClient
from coach.metrics.overused import find_overused

LABEL = "AI 제안 (사전에 없는 표현)"
DRAFT = "오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다."
PHRASE = "진짜 너무 피곤했다"  # the first phrase the coach marks in DRAFT


def test_a_fragment_is_accepted_and_a_sentence_or_a_copy_is_not():
    assert check_proposal("물먹은 솜처럼 가라앉다", PHRASE, DRAFT) is None
    assert check_proposal("", PHRASE, DRAFT)
    assert check_proposal("나는 오늘 물먹은 솜처럼 가라앉아 아무것도 하지 못했다.", PHRASE, DRAFT)  # a sentence
    assert check_proposal("하나 둘 셋 넷 다섯 여섯", PHRASE, DRAFT)  # too many words for a fragment
    assert check_proposal("진짜 너무 피곤했다 솜처럼", PHRASE, DRAFT)  # contains the user's phrase
    assert check_proposal("너무 피곤하고 하기 싫은 몸", PHRASE, DRAFT)  # copies the user's own words


def test_the_prompt_mentions_own_proposals_only_when_the_situation_is_literary():
    assert "own_proposals" in prompts.suggestion(literary=True)
    assert "own_proposals" not in prompts.suggestion()


DICT = {"기진맥진하다": "1"}


def get(url, params, timeout):
    q = params["q"]
    if url.endswith("/search"):
        items = [{"word": q, "sense": [{"target_code": DICT[q]}]}] if q in DICT else []
        return Response({"channel": {"item": items}})
    return Response({"channel": {"item": {"senseInfo": {
        "definition": "몹시 지쳐서 기운이 없다.", "example_info": [{"example": "지어낸 예문이다."}]}}}})


def proposal(expression="물먹은 솜처럼 가라앉다", reason="몸이 무거운 느낌을 솜에 빗댔다", replaces=PHRASE):
    return {"replaces": replaces, "expression": expression, "reason": reason}


def suggest(*proposals, dictionary=True):
    picks = [{"target_code": "1", "level": "어른스럽게", "replaces": PHRASE}] if dictionary else []
    return call("suggest_expressions", reason="맞다", suggestions=picks, own_proposals=list(proposals))


def search():
    return call("search_dictionary", query="기진맥진하다", kind="word", reason="확인")


def run(*replies, situation="멋드러지게", log=None):
    model, log = FakeModel(*replies), log or DecisionLog()
    result = suggestion_stage(model, DictionaryClient("k", get=get), DRAFT, find_overused(DRAFT), "", log,
                              blocked=set(), situation=situation)
    return result, model, log


def test_proposals_are_kept_apart_from_the_dictionary_suggestions_and_their_reason_is_logged():
    result, _, log = run(search(), suggest(proposal(), proposal("바닥에 눕는 마음")))
    assert [s["headword"] for s in result["suggestions"]] == ["기진맥진하다"]  # only dictionary entries here
    assert [p["expression"] for p in result["proposals"]] == ["물먹은 솜처럼 가라앉다", "바닥에 눕는 마음"]
    assert all(p["replaces"] == PHRASE and p["reason"] for p in result["proposals"])
    logged = [e for e in log.entries if e["decision"] == "ai proposal"]
    assert len(logged) == 2 and "솜에 빗댔다" in logged[0]["reason"]


def test_at_most_two_per_phrase_and_bad_ones_are_dropped_alone():
    many = [proposal("첫째 조각"), proposal("둘째 조각"), proposal("셋째 조각")]
    result, _, _ = run(search(), suggest(*many))
    assert len(result["proposals"]) == 2
    log = DecisionLog()
    result, _, _ = run(search(), suggest(proposal("그날의 나는 솜이었다."), proposal(),
                                         proposal("다른 조각", replaces="글에 없는 구절"),
                                         proposal("이유 없는 조각", reason="")), log=log)
    assert [p["expression"] for p in result["proposals"]] == ["물먹은 솜처럼 가라앉다"]
    assert sum(e["decision"] == "ai proposal rejected" for e in log.entries) == 3


def test_without_the_literary_situation_the_tool_has_no_such_field_and_any_proposal_is_ignored():
    result, model, _ = run(search(), suggest(proposal()), situation="어른스럽게")
    assert result["proposals"] == []
    schema = [t for t in model.requests[-1]["tools"]]
    assert schema == ["suggest_expressions"]


def test_proposals_alone_are_a_result_not_an_error():
    result, _, _ = run(search(), suggest(proposal(), dictionary=False))
    assert result["error"] is None and result["suggestions"] == [] and len(result["proposals"]) == 1


def test_they_are_never_part_of_r1(tmp_path):
    entry = {"suggestions": [], "ai_proposals": [{"expression": "물먹은 솜처럼 가라앉다", "target_code": "9",
                                                  "examples": ["x"], "definition": "x", "headword": "x"}]}
    assert check_r1([entry], tmp_path, needed=1)["distinct"] == 0


def page(tmp_path, situation):
    services = fake_services(
        tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "어른스럽게", "replaces": PHRASE}],
             own_proposals=[proposal()]))
    at = send(start(services))
    if situation:
        at.radio(key="level").set_value(situation).run()
    at.button(key="suggest").click().run()
    assert not at.exception
    return at, services


def test_the_page_labels_the_ai_fragment_and_gives_it_no_insert_toggle(tmp_path):
    at, services = page(tmp_path, "멋드러지게")
    shown = texts(at)
    assert LABEL in shown and "물먹은 솜처럼 가라앉다" in shown
    assert len([t for t in at.toggle if t.label == "넣어 보기"]) == 1  # only the dictionary expression
    record = services.store.entries()[0]
    assert record["ai_proposals"][0]["expression"] == "물먹은 솜처럼 가라앉다"
    assert all("물먹은" not in json.dumps(s, ensure_ascii=False) for s in record["suggestions"])
    assert "솜에 빗댔다" in shown  # the agent's reason is in 코치의 생각


def test_the_page_shows_none_when_the_situation_is_not_literary(tmp_path):
    at, _ = page(tmp_path, "어른스럽게")
    assert LABEL not in texts(at) and "물먹은" not in texts(at)
