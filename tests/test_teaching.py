"""An awkward judgement teaches: the exact part, the problem in plain Korean, and 2-3 ways to
phrase THAT PART, each with when to use it. A full example sentence is made in the same call but
stays hidden until I ask for it, and it is never put in my text. A rejected piece is dropped
alone; the reason is never hidden."""
import json

import pytest
from fakes import FakeModel, call
from test_app import suggested, texts

from coach.agent.guard import check_alternative, check_example, check_part
from coach.agent.log import DecisionLog
from coach.example_use import example_use
from coach.tools.judge_sentence import SCHEMA, judge_revision

DRAFT = "내 친구는 진짜 아는 사람이 많다. 어제는 비가 왔다.\n그래서 집에 있었다."
REVISED = "내 친구는 발이 넓다. 어제는 비가 왔다.\n그래서 종일 집에서 뒹굴었다."
SENTENCE = "그래서 종일 집에서 뒹굴었다."
ENTRY = {"target_code": "603249", "headword": "발이 넓다",
         "variants": ["발이 넓다", "발 넓다"], "definition": "아는 사람이 많다."}
OTHER = {"target_code": "1", "headword": "흡족하다", "variants": ["흡족하다"], "definition": "뜻"}
REASON = "‘종일’은 하루 종일이라는 뜻인데, 끝이 한 번 일어난 일처럼 끝나서 서로 맞지 않아요."
ALTS = [{"pattern": "하루 종일 … 보냈다", "when": "시간을 말할 때"},
        {"pattern": "… 뒹굴며 쉬었다", "when": "한 일을 이어서 말할 때"}]
EXAMPLE = "비가 와서 하루 종일 집에서 쉬었다."


def awkward(part="종일 집에서", reason=REASON, alternatives=ALTS, example=EXAMPLE,
            question="어느 부분이 걸리나요?"):
    return call("report_judgements", results=[
        {"number": 1, "natural": True, "reason": "좋아요."},
        {"number": 2, "natural": False, "reason": reason, "question": question, "part": part,
         "alternatives": alternatives, "example": example}])


def second(model, log=None):
    log = log or DecisionLog()
    return judge_revision(model, DRAFT, REVISED, [ENTRY, OTHER], log)["sentences"][1], log


def test_an_awkward_judgement_has_part_reason_alternatives_and_a_hidden_example():
    model = FakeModel(awkward())
    item, _ = second(model)
    assert item["part"] == "종일 집에서" and item["reason"] == REASON
    assert item["alternatives"] == ALTS and item["example"] == EXAMPLE
    assert len(model.requests) == 1  # the example costs no extra call


def test_a_natural_judgement_carries_nothing_extra():
    reply = call("report_judgements", results=[
        {"number": 1, "natural": True, "reason": "좋아요.", "part": "발이 넓다",
         "alternatives": ALTS, "example": EXAMPLE},
        {"number": 2, "natural": True, "reason": "좋아요."}])
    first = judge_revision(FakeModel(reply), DRAFT, REVISED, [ENTRY], DecisionLog())["sentences"][0]
    assert (first["part"], first["alternatives"], first["example"]) == ("", [], "")


def test_the_schema_asks_for_part_alternatives_and_example():
    items = SCHEMA["function"]["parameters"]["properties"]["results"]["items"]
    assert {"part", "alternatives", "example"} <= set(items["properties"])
    assert not {"part", "alternatives", "example"} & set(items["required"])
    alternative = items["properties"]["alternatives"]["items"]["properties"]
    assert set(alternative) == {"pattern", "when"}


def test_the_instructions_ask_for_alternatives_for_that_part_only():
    model = FakeModel(awkward())
    second(model)
    system = model.requests[0]["messages"][0]["content"]
    assert "쉬운 말" in system and "…" in system and "그 부분만" in system
    assert "다른 주제" not in system  # the unrelated-topic example is gone


def test_at_most_three_alternatives_are_kept():
    many = ALTS + [{"pattern": "… 보내며 지냈다", "when": "지낸 모습을 말할 때"},
                   {"pattern": "… 누워 있었다", "when": "움직임이 없을 때"}]
    item, _ = second(FakeModel(awkward(alternatives=many)))
    assert item["alternatives"] == many[:3]


@pytest.mark.parametrize("bad", [
    {"pattern": "그래서 종일 집에서 뒹굴었다", "when": "그대로"},          # no … : a whole sentence
    {"pattern": "그래서 종일 집에서 뒹굴었다 …", "when": "내 글을 거의 그대로"},  # copies my words
    {"pattern": "… " + "보냈다 " * 12, "when": "너무 길다"},             # too long
    {"pattern": "… 보냈다", "when": ""},                              # no "when"
    {"pattern": "", "when": "빈 것"},
    "문자열",
])
def test_a_bad_alternative_is_dropped_alone(bad):
    log = DecisionLog()
    item, _ = second(FakeModel(awkward(alternatives=[ALTS[0], bad])), log)
    assert item["alternatives"] == [ALTS[0]]
    assert item["reason"] == REASON and item["example"] == EXAMPLE
    assert any(e["decision"] == "alternative dropped" for e in log.entries)


def test_when_every_alternative_is_bad_the_reason_still_shows():
    item, _ = second(FakeModel(awkward(alternatives=[{"pattern": "문장", "when": "x"}])))
    assert item["alternatives"] == [] and item["reason"] == REASON and item["part"]


@pytest.mark.parametrize("example", [
    "비가 와서 왜 집에서 쉬었을까?",                    # a question
    "비가 와서 집에서 쉬었다. 동생도 쉬었다.",           # more than one sentence
    SENTENCE,                                         # my own sentence again
    "비가 " + "와서 " * 60 + "쉬었다.",                 # too long
    "",
])
def test_a_bad_example_is_dropped_alone(example):
    log = DecisionLog()
    item, _ = second(FakeModel(awkward(example=example)), log)
    assert item["example"] == ""
    assert item["reason"] == REASON and item["alternatives"] == ALTS and item["part"]
    assert not any(e["step"] == "show_example" for e in log.entries)
    if example:
        assert any(e["decision"] == "example dropped" and e["reason"] for e in log.entries)


def test_an_example_may_use_my_own_words():
    item, _ = second(FakeModel(awkward(example="어제는 비가 와서 종일 집에서 쉬며 지냈다.")))
    assert item["example"] == "어제는 비가 와서 종일 집에서 쉬며 지냈다."


@pytest.mark.parametrize("part", ["그래서 종일 집에서 뒹굴었다", "집에서 쉬었다", "", "비가 와서"])
def test_a_bad_part_is_dropped_alone(part):
    item, log = second(FakeModel(awkward(part=part)))
    assert item["part"] == "" and item["reason"] == REASON and item["alternatives"] == ALTS
    if part:
        assert any(e["decision"] == "part dropped" for e in log.entries)


def test_a_reason_that_writes_a_sentence_is_hidden_but_the_rest_stays():
    item, _ = second(FakeModel(awkward(reason="이렇게 써 보세요: 그는 마당발이다.")))
    assert "마당발" not in json.dumps(item, ensure_ascii=False)
    assert item["reason"] and item["alternatives"] == ALTS


def test_guard_checks_return_why_or_none():
    mine = DRAFT + "\n" + REVISED
    assert check_part("종일 집에서", SENTENCE) is None
    assert check_part("종일 집에서 뒹굴었다 그래서", SENTENCE)
    assert check_alternative(ALTS[0], mine) is None
    assert check_alternative({"pattern": "문장", "when": "x"}, mine)
    assert check_example(EXAMPLE, SENTENCE) is None
    assert check_example(SENTENCE, SENTENCE)
    assert check_example("비가 왔을까?", SENTENCE)


def test_an_offered_example_is_logged_when_it_is_made():
    _, log = second(FakeModel(awkward()))
    assert [e["decision"] for e in log.entries if e["step"] == "show_example"] == ["offered"]


# --- the page ---------------------------------------------------------------------------

PAGE_REVISED = "오늘 진짜 너무 피곤했다. 손가락 하나 들기 싫은 아무것도 했다."
PAGE_REPLY = call("report_judgements", results=[{
    "number": 1, "natural": False, "reason": "주어와 끝맺음이 맞지 않아요.",
    "question": "소리 내어 읽으면 어디가 걸리나요?", "part": "손가락 하나",
    "alternatives": [{"pattern": "손가락 … 들 힘도 없다", "when": "힘이 없음을 말할 때"},
                     {"pattern": "… 들기조차 싫었다", "when": "싫은 마음을 세게 말할 때"}],
    "example": "그날은 손가락 하나 까딱할 힘도 없었다."}])


def judged(tmp_path):
    at, services = suggested(tmp_path, PAGE_REPLY)
    at.text_area(key="revised_input").input(PAGE_REVISED)
    at.button(key="judge").click().run()
    assert not at.exception
    return at, services


def test_the_page_shows_part_reason_and_alternatives_but_hides_the_example(tmp_path):
    at, _ = judged(tmp_path)
    page = texts(at)
    assert "조금 어색해요" in page and "손가락 하나" in page and "끝맺음이 맞지 않아요" in page
    assert "손가락 … 들 힘도 없다" in page and "힘이 없음을 말할 때" in page
    assert "… 들기조차 싫었다" in page and "싫은 마음을 세게 말할 때" in page
    assert "그날은 손가락 하나 까딱할 힘도 없었다." not in page and "코치 예시" not in page
    assert at.button(key="example_0").label == "예시 문장 보기"


def test_clicking_shows_the_example_labelled_and_never_touches_my_text(tmp_path):
    at, _ = judged(tmp_path)
    at.button(key="example_0").click().run()
    assert not at.exception
    page = texts(at)
    assert "코치 예시" in page and "그날은 손가락 하나 까딱할 힘도 없었다." in page
    assert at.text_area(key="revised_input").value == PAGE_REVISED  # nothing inserted
    assert "그날은 손가락" not in at.text_area(key="revised_input").value


def test_a_dropped_example_has_no_button_and_the_explanation_stays(tmp_path):
    reply = call("report_judgements", results=[{
        "number": 1, "natural": False, "reason": "주어와 끝맺음이 맞지 않아요.",
        "part": "손가락 하나", "alternatives": [], "example": "왜 힘이 없었을까?"}])
    at, _ = suggested(tmp_path, reply)
    at.text_area(key="revised_input").input(PAGE_REVISED)
    at.button(key="judge").click().run()
    assert "주어와 끝맺음이 맞지 않아요." in texts(at)
    assert not [b for b in at.button if b.key and b.key.startswith("example_")]


def test_opening_an_example_is_logged_once_and_saved(tmp_path):
    at, services = judged(tmp_path)
    assert example_use(services.log.entries) == {"offered": 1, "opened": 0}
    at.button(key="example_0").click().run()
    at.button(key="judge").click().run()  # any later rerun must not log it again
    assert example_use(services.log.entries)["opened"] == 1
    sentence = services.store.entries()[0]["judgement"]["sentences"][0]
    assert sentence["example_opened"] is True


def test_an_unopened_example_is_saved_as_not_opened(tmp_path):
    _, services = judged(tmp_path)
    assert services.store.entries()[0]["judgement"]["sentences"][0]["example_opened"] is False


def test_example_use_counts_offers_and_openings():
    entries = [{"step": "show_example", "decision": d, "reason": "r"}
               for d in ("offered", "offered", "offered", "opened")]
    entries.append({"step": "judge_sentence", "decision": "awkward", "reason": "r"})
    assert example_use(entries) == {"offered": 3, "opened": 1}
