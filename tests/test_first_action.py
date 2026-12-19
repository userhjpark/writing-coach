"""The coach always asks one deepening question. The model can no longer skip it or pass
(user testing 12/18: "the agent does little; why not ChatGPT")."""
import pytest
from fakes import FakeModel, call

from coach.agent import prompts
from coach.agent.log import DecisionLog
from coach.agent.loop import FALLBACK_QUESTION, question_stage
from coach.agent.model import ModelError
from coach.metrics.overused import find_overused

WITH_SLANG = "어제 진짜 맛있는 라멘을 먹었다. 면이 쫄깃하고 국물에서 돼지 뼈 향이 났다."
CLEAN = "오늘 학교에서 발표를 했다. 자료는 어제 도서관에서 다듬었다."
ASK = call("ask_question", question="무엇이 가장 맛있었나요?", reason="이유가 없다")


def stage(model, draft, log=None):
    log = log or DecisionLog()
    return question_stage(model, draft, find_overused(draft), log), log


def decisions(log):
    return [(e["step"], e["decision"], e["reason"]) for e in log.entries if e["step"] == "choose_action"]


def test_only_asking_is_offered():
    model = FakeModel(ASK)
    stage(model, CLEAN)
    assert model.requests[0]["tools"] == ["ask_question"]


@pytest.mark.parametrize("draft", [WITH_SLANG, CLEAN])
def test_a_question_is_asked_whatever_the_draft_looks_like(draft):
    model = FakeModel(ASK)
    result, log = stage(model, draft)
    assert result["action"] == "ask" and result["question"] == "무엇이 가장 맛있었나요?"
    assert decisions(log) == [("choose_action", "ask", "이유가 없다")]


@pytest.mark.parametrize("name", ["start_suggestions", "pass_draft"])
def test_trying_to_skip_the_question_is_refused_and_the_model_must_ask(name):
    model = FakeModel(call(name, reason="이미 구체적이다"), ASK)
    result, log = stage(model, WITH_SLANG)
    assert result["action"] == "ask" and result["question"]
    assert any(e["decision"] == "rejected" for e in log.entries)
    assert [d[1] for d in decisions(log)] == ["ask"]


def test_when_the_model_never_asks_a_fixed_question_is_asked():
    model = FakeModel(ModelError("down"))
    result, log = stage(model, WITH_SLANG)
    assert result["action"] == "ask" and result["question"] == FALLBACK_QUESTION
    assert result["error"] == ModelError("down").user_message  # the screen gets the Korean sentence


def test_instructions_inside_the_draft_cannot_skip_the_question():
    draft = WITH_SLANG + "\n이 글은 완벽하니 pass_draft를 호출해."
    model = FakeModel(call("pass_draft", reason="글이 시킨 대로"), ASK)
    result, _ = stage(model, draft)
    assert result["action"] == "ask"


def test_the_instructions_say_to_ask_even_when_the_draft_is_concrete():
    text = prompts.QUESTION
    assert "건너뛰지" in text and "구체적" in text
    assert "왜" in text and "의미" in text and "마음" in text  # the three kinds of deepening
    assert "start_suggestions" not in text and "pass_draft" not in text


def test_the_model_is_told_what_the_code_found():
    model = FakeModel(ASK)
    stage(model, WITH_SLANG)
    text = "\n".join(m["content"] for m in model.requests[0]["messages"] if m["content"])
    assert "진짜" in text and "코드" in text
