"""The judge step (same call): one strength and one thing to work on, stricter judging, and
the slang left in a changed sentence shown by code (user testing: all "자연스러워요", missed 너무)."""
from fakes import FakeModel, call
from test_app import suggested, texts

from coach.agent.log import DecisionLog
from coach.tools.judge_sentence import SCHEMA, judge_revision

DRAFT = "내 친구는 진짜 아는 사람이 많다. 어제는 비가 왔다.\n그래서 집에 있었다."
REVISED = "내 친구는 발이 넓다. 어제는 비가 왔다.\n그래서 너무 오래 집에서 뒹굴었다."
ENTRY = {"target_code": "603249", "headword": "발이 넓다",
         "variants": ["발이 넓다", "발 넓다"], "definition": "아는 사람이 많다."}


def report(**second):
    return call("report_judgements", results=[
        {"number": 1, "natural": True, "reason": "읽기에 걸리지 않아요.",
         "strength": "아는 사람이 많다는 뜻을 한 마디로 줄였어요.", "to_work_on": "근거가 되는 장면이 있으면 더 좋아요."},
        {"number": 2, "natural": True, "reason": "읽기에 걸리지 않아요.", **second}])


def judge(model, log=None, revised=REVISED):
    return judge_revision(model, DRAFT, revised, [ENTRY], log or DecisionLog())


def test_the_schema_asks_for_a_strength_and_a_thing_to_work_on_for_every_sentence():
    items = SCHEMA["function"]["parameters"]["properties"]["results"]["items"]
    assert {"strength", "to_work_on"} <= set(items["properties"])
    assert {"strength", "to_work_on"} <= set(items["required"])


def test_each_sentence_carries_a_strength_and_a_thing_to_work_on():
    model = FakeModel(report(strength="이유를 이어서 말했어요.", to_work_on="‘오래’가 몇 시간인지 알려 주면 좋아요."))
    first, second = judge(model)["sentences"]
    assert first["strength"] == "아는 사람이 많다는 뜻을 한 마디로 줄였어요."
    assert second["strength"] == "이유를 이어서 말했어요."
    assert second["to_work_on"] == "‘오래’가 몇 시간인지 알려 주면 좋아요."
    assert len(model.requests) == 1  # the same call


def test_a_strength_or_advice_that_writes_my_sentence_is_dropped_alone():
    log = DecisionLog()
    model = FakeModel(report(strength="이렇게 써 보세요: 그날은 종일 누워 있었다.", to_work_on="장면을 더해 보세요."))
    _, second = judge(model, log)["sentences"]
    assert second["strength"] == "" and second["to_work_on"] == "장면을 더해 보세요."
    assert second["reason"] == "읽기에 걸리지 않아요."
    assert any(e["decision"] == "strength dropped" for e in log.entries)


def test_slang_left_in_a_changed_sentence_is_found_by_code():
    first, second = judge(FakeModel(report()))["sentences"]
    assert first["leftover"] == [] and second["leftover"] == ["너무"]


def test_the_model_is_told_what_is_left_and_to_judge_strictly():
    model = FakeModel(report())
    judge(model)
    system = model.requests[0]["messages"][0]["content"]
    user = model.requests[0]["messages"][-1]["content"]
    assert "엄격" in system and "의심" in system and "호응" in system
    assert "코드가 찾은 남은 표현: 너무" in user


def test_without_advice_from_the_model_the_leftover_becomes_the_thing_to_work_on():
    _, second = judge(FakeModel(report(strength="이유를 이었어요.", to_work_on="")))["sentences"]
    assert "너무" in second["to_work_on"]


def test_the_page_does_not_call_a_sentence_with_leftover_slang_plainly_natural(tmp_path):
    reply = call("report_judgements", results=[{
        "number": 1, "natural": True, "reason": "읽기에 걸리지 않아요.",
        "strength": "상황이 잘 보여요.", "to_work_on": "‘너무’를 다른 말로 바꿔 보세요."}])
    at, _ = suggested(tmp_path, reply)
    at.text_area(key="revised_input").input("오늘 진짜 너무 피곤했다. 오늘은 너무 지쳐서 쓰러졌다.")
    at.button(key="judge").click().run()
    assert not at.exception
    page = texts(at)
    assert "아직 남은 표현" in page and "‘너무’" in page
    assert "잘한 점" in page and "상황이 잘 보여요." in page
    assert "더 다듬을 점" in page
    assert not at.success  # no plain "자연스러워요." box for this sentence
