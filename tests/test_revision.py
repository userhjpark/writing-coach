"""Judging a revision of the whole draft: only changed sentences go to the model."""
import json

import pytest
from fakes import FakeModel, call

from coach.agent.log import DecisionLog
from coach.agent.model import ModelClient
from coach.metrics.changes import changed_sentences
from coach.tools.judge_sentence import judge_revision

DRAFT = "내 친구는 진짜 아는 사람이 많다. 어제는 비가 왔다.\n그래서 집에 있었다."
REVISED = "내 친구는 발이 넓다. 어제는 비가 왔다.\n그래서 종일 집에서 뒹굴었다."
ENTRY = {"target_code": "603249", "headword": "발이 넓다",
         "variants": ["발이 넓다", "발 넓다"], "definition": "아는 사람이 많다."}
OTHER = {"target_code": "1", "headword": "흡족하다", "variants": ["흡족하다"], "definition": "뜻"}


def report(*results):
    return call("report_judgements", results=[
        {"number": n, "natural": ok, "reason": why, "question": q} for n, ok, why, q in results])


GOOD = report((1, True, "자연스러워요.", ""), (2, False, "조금 갑작스러워요.", "무엇을 하며 보냈나요?"))


def judge(model, revised=REVISED, log=None):
    return judge_revision(model, DRAFT, revised, [ENTRY, OTHER], log or DecisionLog())


def test_only_changed_sentences_are_found_with_their_positions():
    changed = changed_sentences(DRAFT, REVISED)
    assert [c["sentence"] for c in changed] == ["내 친구는 발이 넓다.", "그래서 종일 집에서 뒹굴었다."]
    assert all(REVISED[c["start"]:c["end"]] == c["sentence"] for c in changed)


def test_an_added_sentence_is_a_change():
    (added,) = changed_sentences(DRAFT, DRAFT + " 심심했다.")
    assert added["sentence"] == "심심했다."


@pytest.mark.parametrize("revised", [DRAFT, "  " + DRAFT.replace(" ", "  ") + "\n"])
def test_nothing_changed_means_no_model_call(revised):
    model, log = FakeModel(), DecisionLog()
    result = judge(model, revised, log)
    assert model.requests == []
    assert result["sentences"] == [] and result["error"] is None
    assert "고친 곳이 없어요" in result["message"]
    assert log.entries[-1]["reason"]


def test_deleting_only_costs_no_model_call():
    model = FakeModel()
    result = judge(model, "내 친구는 진짜 아는 사람이 많다.")
    assert model.requests == [] and result["sentences"] == [] and result["message"]


def test_each_changed_sentence_gets_a_judgement_in_one_call():
    model = FakeModel(GOOD)
    first, second = judge(model)["sentences"]
    assert len(model.requests) == 1
    assert first["natural"] is True and first["used"] == ["발이 넓다"]
    assert second["natural"] is False and second["used"] == []
    assert second["question"] == "무엇을 하며 보냈나요?"


def test_unchanged_sentences_are_not_sent():
    model = FakeModel(GOOD)
    judge(model)
    sent = model.requests[0]["messages"][1]["content"]
    assert "발이 넓다" in sent and "어제는 비가 왔다" not in sent


def test_a_sentence_the_model_skips_is_marked_not_judged():
    first, second = judge(FakeModel(report((1, True, "좋아요.", ""))))["sentences"]
    assert first["natural"] is True and second["natural"] is None and second["reason"]


def test_ghostwritten_feedback_is_blocked_and_no_rewrite_comes_through():
    reply = call("report_judgements", results=[
        {"number": 1, "natural": False, "reason": "이렇게 써 보세요: 그는 마당발이다.",
         "question": "그는 마당발이다.", "rewritten": "내가 대신 쓴 문장"},
        {"number": 2, "natural": True, "reason": "좋아요."}])
    log = DecisionLog()
    result = judge(FakeModel(reply), log=log)
    dumped = json.dumps([result, log.entries], ensure_ascii=False)
    assert "마당발" not in dumped and "내가 대신 쓴 문장" not in dumped
    assert result["sentences"][0]["question"].endswith("?")


@pytest.mark.parametrize("reply", [{"role": "assistant", "content": "좋아요"}, report()])
def test_an_unusable_reply_is_an_error(reply):
    assert judge(FakeModel(reply))["error"]


def test_judging_stays_within_the_call_cap():
    sent = []

    def post(url, headers, json, timeout):
        from fakes import Response
        sent.append(1)
        return Response({}, 429)

    model = ModelClient("k", "v/m:free", post=post, sleep=lambda s: None)
    assert judge(model)["error"]
    assert len(sent) == 2  # one request and one retry
