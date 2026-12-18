"""An awkward judgement teaches: the exact part, the problem in plain Korean, and one short
example on an unrelated topic. A rejected example never hides the explanation."""
import json

import pytest
from fakes import FakeModel, call
from test_app import suggested, texts

from coach.agent.guard import check_example, check_part
from coach.agent.log import DecisionLog
from coach.tools.judge_sentence import SCHEMA, judge_revision

DRAFT = "내 친구는 진짜 아는 사람이 많다. 어제는 비가 왔다.\n그래서 집에 있었다."
REVISED = "내 친구는 발이 넓다. 어제는 비가 왔다.\n그래서 종일 집에서 뒹굴었다."
ENTRY = {"target_code": "603249", "headword": "발이 넓다",
         "variants": ["발이 넓다", "발 넓다"], "definition": "아는 사람이 많다."}
OTHER = {"target_code": "1", "headword": "흡족하다", "variants": ["흡족하다"], "definition": "뜻"}
REASON = "‘종일’은 하루 종일이라는 뜻인데, 끝이 한 번 일어난 일처럼 끝나서 서로 맞지 않아요."
GOOD_EXAMPLE = "아기가 울어서 엄마가 안았다."


def awkward(part="종일 집에서", reason=REASON, example=GOOD_EXAMPLE, question="어느 부분이 걸리나요?"):
    return call("report_judgements", results=[
        {"number": 1, "natural": True, "reason": "좋아요."},
        {"number": 2, "natural": False, "reason": reason, "question": question,
         "part": part, "example": example}])


def second(model, log=None):
    log = log or DecisionLog()
    return judge_revision(model, DRAFT, REVISED, [ENTRY, OTHER], log)["sentences"][1], log


def test_an_awkward_judgement_shows_the_part_the_reason_and_an_example():
    item, _ = second(FakeModel(awkward()))
    assert item["part"] == "종일 집에서"
    assert item["reason"] == REASON
    assert item["example"] == GOOD_EXAMPLE


def test_a_natural_judgement_carries_no_part_or_example():
    reply = call("report_judgements", results=[
        {"number": 1, "natural": True, "reason": "좋아요.", "part": "발이 넓다", "example": GOOD_EXAMPLE},
        {"number": 2, "natural": True, "reason": "좋아요."}])
    first = judge_revision(FakeModel(reply), DRAFT, REVISED, [ENTRY], DecisionLog())["sentences"][0]
    assert first["part"] == "" and first["example"] == ""


def test_the_schema_asks_for_a_part_and_an_example():
    properties = SCHEMA["function"]["parameters"]["properties"]["results"]["items"]["properties"]
    assert {"part", "example"} <= set(properties)
    assert "part" not in SCHEMA["function"]["parameters"]["properties"]["results"]["items"]["required"]


def test_the_instructions_ask_for_plain_korean_and_an_unrelated_topic():
    model = FakeModel(awkward())
    second(model)
    system = model.requests[0]["messages"][0]["content"]
    assert "쉬운 말" in system and "다른 주제" in system and "내 글의 낱말" in system


@pytest.mark.parametrize("example", [
    "그래서 종일 집에서 뒹굴었다.",             # my own sentence
    "친구가 울어서 엄마가 안았다.",              # reuses my content word (친구)
    "종일 비가 와서 우산을 챙겼다.",             # reuses 종일, 비
    "발이 넓은 사람은 많다.",                    # reuses my headword and word
    "아기가 울어서 엄마가 안았다. 동생도 울었다.",  # more than one sentence
    "아기가 울어서 엄마가 왜 안았을까?",          # a question
    "이렇게 써 보세요: 아기가 울어서 엄마가 안았다.",  # an offer
    "아기가 " + "울어서 " * 30 + "안았다.",       # too long
    "",
])
def test_a_bad_example_is_dropped_but_the_reason_stays(example):
    log = DecisionLog()
    item, _ = second(FakeModel(awkward(example=example)), log)
    assert item["example"] == ""
    assert item["reason"] == REASON and item["natural"] is False and item["part"] == "종일 집에서"
    if example:
        assert any(e["decision"] == "example dropped" and e["reason"] for e in log.entries)


@pytest.mark.parametrize("part", ["그래서 종일 집에서 뒹굴었다", "집에서 쉬었다", "", "비가 와서"])
def test_a_bad_part_is_dropped_but_the_reason_and_example_stay(part):
    # more than three eojeol, or words that are not in this sentence
    item, log = second(FakeModel(awkward(part=part)))
    assert item["part"] == "" and item["reason"] == REASON and item["example"] == GOOD_EXAMPLE
    if part:
        assert any(e["decision"] == "part dropped" for e in log.entries)


def test_a_part_may_differ_from_the_sentence_only_in_spacing_and_punctuation():
    item, _ = second(FakeModel(awkward(part="종일  집에서,")))
    assert item["part"]


def test_a_reason_that_writes_a_sentence_is_hidden_but_the_example_is_judged_apart():
    item, _ = second(FakeModel(awkward(reason="이렇게 써 보세요: 그는 마당발이다.")))
    assert "마당발" not in json.dumps(item, ensure_ascii=False)
    assert item["reason"] and item["natural"] is False


def test_check_example_and_check_part_return_why_or_none():
    written = DRAFT + "\n" + REVISED
    assert check_example(GOOD_EXAMPLE, written) is None
    assert check_example("친구가 울었다.", written)
    assert check_part("종일 집에서", "그래서 종일 집에서 뒹굴었다.") is None
    assert check_part("종일 집에서 뒹굴었다 그래서", "그래서 종일 집에서 뒹굴었다.")


def test_the_page_teaches_when_a_sentence_is_awkward(tmp_path):
    reply = call("report_judgements", results=[{
        "number": 1, "natural": False, "reason": "손가락은 하나라서 ‘하나 까딱’의 뜻과 끝이 안 맞아요.",
        "question": "소리 내어 읽으면 어디가 걸리나요?", "part": "손가락 하나", "example": GOOD_EXAMPLE}])
    at, _ = suggested(tmp_path, reply)
    at.text_area(key="revised_input").input(
        "오늘 진짜 너무 피곤했다. 손가락 하나 들기 싫은 아무것도 했다.")
    at.button(key="judge").click().run()
    assert not at.exception
    page = texts(at)
    assert "조금 어색해요" in page
    assert "손가락 하나" in page and "끝이 안 맞아요" in page
    assert GOOD_EXAMPLE in page and "다른 주제" in page


def test_a_dropped_example_still_leaves_the_explanation_on_the_page(tmp_path):
    reply = call("report_judgements", results=[{
        "number": 1, "natural": False, "reason": "주어와 끝이 맞지 않아요.",
        "part": "손가락 하나", "example": "손가락이 아파서 쉬었다."}])  # reuses my word
    at, _ = suggested(tmp_path, reply)
    at.text_area(key="revised_input").input(
        "오늘 진짜 너무 피곤했다. 손가락 하나 들기 싫은 아무것도 했다.")
    at.button(key="judge").click().run()
    page = texts(at)
    assert "주어와 끝이 맞지 않아요." in page and "손가락이 아파서" not in page
