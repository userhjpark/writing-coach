"""12/19 (user testing): questions do not quote slang back; the decision log has no English left; the calls line is accurate."""
import pytest
from fakes import FakeModel, call
from test_app import fake_services, send, start
from test_korean_ui import korean

from coach.agent import prompts
from coach.agent.log import DecisionLog
from coach.agent.loop import question_stage
from coach.log_view import describe
from coach.metrics.overused import find_overused
from coach.tools import ask_question

DRAFT = "떡볶이가 개꿀이었다. 국물이 진했다. 그래서 다 먹었다."
PLAIN = "떡볶이의 어떤 점이 그렇게 좋았어요?"
SLANGY = "어떤 점이 개꿀이었어요?"


# --- 3. questions do not quote slang ---------------------------------------------------------------

def test_the_slang_in_the_draft_is_found():
    assert "개꿀" in [i["expression"] for i in find_overused(DRAFT)["items"]]


def test_a_question_that_repeats_the_slang_is_rejected():
    result = ask_question.ask_question(SLANGY, "개꿀", "물어볼게요.", DRAFT, slang=["개꿀"])
    assert result == {"ok": False, "error": "The question repeats slang from the writing; ask in plain words instead."}


def test_the_same_question_in_plain_words_is_accepted():
    assert ask_question.ask_question(PLAIN, "개꿀", "물어볼게요.", DRAFT, slang=["개꿀"])["ok"] is True


def test_a_plain_question_without_slang_info_is_judged_as_before():
    # 12/19: the guard also knows the slang list itself, so SLANGY is now rejected even when no slang is passed in
    assert ask_question.ask_question(PLAIN, "", "이유", DRAFT)["ok"] is True
    assert ask_question.ask_question(SLANGY, "", "이유", DRAFT)["ok"] is False


def stage(*replies):
    log = DecisionLog()
    model = FakeModel(*replies)
    return question_stage(model, DRAFT, find_overused(DRAFT), log), log, model


def test_the_stage_asks_again_when_the_question_quotes_slang():
    result, log, model = stage(call("ask_question", question=SLANGY, about="개꿀", reason="이유"),
                               call("ask_question", question=PLAIN, about="개꿀", reason="이유"))
    assert result["question"] == PLAIN and len(model.requests) == 2
    assert any(e["decision"] == "rejected" and "repeats slang" in e["reason"] for e in log.entries)
    assert "slang" in str(model.requests[1]["messages"][-1])  # the model was told why


def test_the_slang_question_is_never_shown_even_if_the_model_insists():
    result, _, _ = stage(*[call("ask_question", question=SLANGY, about="개꿀", reason="이유")] * 4)
    assert "개꿀" not in result["question"]  # the fixed fallback question has no quotes


def test_the_prompt_and_the_tool_say_to_ask_in_plain_words():
    for text in (prompts.QUESTION, ask_question.SCHEMA["function"]["parameters"]["properties"]["question"]["description"]):
        assert "유행어" in text and "쉬운 말" in text
    assert "떡볶이의 어떤 점이 그렇게 좋았어요?" in prompts.QUESTION


# --- 4. the decision log in Korean ------------------------------------------------------------------

WITHHELD = "(reason withheld by the guard)"


@pytest.mark.parametrize("placeholder", [WITHHELD, "(no reason given)"])
def test_a_withheld_reason_is_shown_in_korean(placeholder):
    line = describe({"step": "suggest_expressions", "decision": "suggested", "reason": placeholder, "target_codes": ["1"]})
    assert korean(line) and "withheld" not in line and "reason" not in line and line.startswith("표현을 골랐어요.")
    line = describe({"step": "search_dictionary", "decision": "searched", "reason": placeholder, "query": "녹초",
                     "results": 2, "error": None})
    assert line.startswith("사전에서 ‘녹초’를 찾았어요.") and "2개" in line and korean(line) and "withheld" not in line


@pytest.mark.parametrize("step, decision", [("ask_question", "asked"), ("choose_action", "ask"),
                                            ("suggest_expressions", "suggested"), ("judge_sentence", "natural"),
                                            ("judge_sentence", "awkward"), ("suggest_expressions", "ai proposal")])
def test_no_step_shows_the_english_placeholder(step, decision):
    for placeholder in (WITHHELD, "(no reason given)"):
        line = describe({"step": step, "decision": decision, "reason": placeholder, "expression": "물결"})
        assert korean(line) and "withheld" not in line and "no reason" not in line and step not in line, line


def test_the_new_slang_rejection_has_a_korean_sentence():
    line = describe({"step": "ask_question", "decision": "rejected",
                     "reason": "The question repeats slang from the writing; ask in plain words instead."})
    assert korean(line) and "slang" not in line


def test_the_log_keeps_the_english_placeholder_underneath(tmp_path):
    result, log, _ = stage(call("ask_question", question=PLAIN, about="개꿀", reason="이렇게 써 보세요: 정말 개꿀이었다."))
    assert any(e["reason"] == WITHHELD for e in log.entries)


# --- 5. the remaining-calls line --------------------------------------------------------------------

def test_the_line_says_the_coach_is_paid_and_what_the_daily_cap_is(tmp_path):
    from coach.agent.model import DAILY_LIMIT, ModelClient
    from fakes import Response
    from test_public_coach import Post
    services = fake_services(tmp_path)
    reply = {"choices": [{"message": call("ask_question", question=PLAIN, reason="이유")}]}
    services.model = ModelClient("k", "anthropic/claude-haiku-5.5", usage_path=tmp_path / "usage.json",
                                 post=Post(Response(reply)), session_limit=10)
    at = send(start(services), DRAFT)
    line = next(c.value for c in at.caption if "남은 모델 호출" in c.value)
    assert "OpenRouter" not in line and "무료" not in line and "1000" not in line
    assert "유료" in line and f"{DAILY_LIMIT}번" in line and "오전 09:00" in line


def test_the_limit_message_does_not_talk_about_a_free_model_either():
    from coach.agent.model import RESET_NOTE
    assert "OpenRouter" not in RESET_NOTE and "무료" not in RESET_NOTE and "1000" not in RESET_NOTE
    assert "유료" in RESET_NOTE and "UTC" in RESET_NOTE and "09:00" in RESET_NOTE
