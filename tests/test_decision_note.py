"""Bug from the public page: the note above the question read like an internal log, mixing 해요체 and 해라체:

  "먼저 질문하기로 했어요: 글은 피곤하고 집중이 안 됐던 상황을 자세히 보여 주는데 '개꿀'이라고 평가한 이유와 그때의 마음은
   드러나지 않아서, 그 의미를 묻는 것이 가장 적절하다고 판단했다."

Now the note is one short, friendly 해요체 sentence said to the writer (about 50 characters at most), e.g.
"'개꿀'이라고 한 이유가 글에 안 보여서 먼저 물어볼게요." The model is asked for that in its prompt; if it ignores the
rule, code shortens or rewrites it. The model's full reason stays in the decision log."""
import re

import pytest
from fakes import FakeModel, call
from test_app import fake_services, send, start
from test_design_feedback import walk

from coach.agent import prompts
from coach.agent.log import DecisionLog
from coach.agent.loop import question_stage
from coach.metrics.overused import find_overused
from coach.note import MAX_NOTE, friendly_note, is_friendly_note
from coach.thoughts import first_decision
from coach.tools import ask_question

LONG = ("글은 피곤하고 집중이 안 됐던 상황을 자세히 보여 주는데 '개꿀'이라고 평가한 이유와 그때의 마음은 "
        "드러나지 않아서, 그 의미를 묻는 것이 가장 적절하다고 판단했다.")
GOOD = "'개꿀'이라고 한 이유가 글에 안 보여서 먼저 물어볼게요."
DRAFT = "오늘 시험이 끝나서 개꿀이었다. 그런데 몸이 무겁고 머리가 멍했다."


# --- what counts as a good note --------------------------------------------------------------------

@pytest.mark.parametrize("text", [GOOD, "그때 마음이 궁금해서 먼저 물어볼게요.", "먼저 물어볼게요", "이유가 궁금해요!"])
def test_a_short_haeyo_sentence_is_a_good_note(text):
    assert is_friendly_note(text)


@pytest.mark.parametrize("text", [
    LONG,                                                         # 해라체, long
    "그 의미를 묻는 것이 가장 적절하다고 판단했다.",                    # 해라체
    "먼저 질문하기로 했어요: 이유가 안 보여서 묻는 것이 적절하다고 판단했다.",  # mixed, with a colon
    "이유가 안 보여요. 그래서 물어볼게요.",                            # two sentences
    "가" * 60 + "요.",                                            # too long
    "", "   ",
])
def test_a_log_like_long_or_mixed_sentence_is_not_a_good_note(text):
    assert not is_friendly_note(text)


def test_the_limit_is_fifty_characters():
    assert MAX_NOTE == 50
    assert is_friendly_note("가" * 49 + "요") and not is_friendly_note("가" * 50 + "요")


# --- the fallback: keep a good note, shorten, or rewrite ---------------------------------------------

def test_a_good_note_from_the_model_is_kept_word_for_word():
    assert friendly_note(GOOD, "개꿀", DRAFT) == GOOD


def test_a_missing_final_mark_is_added():
    assert friendly_note("먼저 물어볼게요", "", DRAFT) == "먼저 물어볼게요."


def test_a_long_log_like_reason_is_rewritten_around_the_part_it_asks_about():
    note = friendly_note(LONG, "개꿀", DRAFT)
    assert note == "‘개꿀’ 부분이 궁금해서 먼저 물어볼게요."
    assert is_friendly_note(note) and len(note) <= MAX_NOTE


def test_without_a_part_it_is_rewritten_without_one():
    note = friendly_note(LONG, "", DRAFT)
    assert note == "글을 읽고 궁금한 점이 있어서 먼저 물어볼게요." and is_friendly_note(note)


def test_a_good_first_sentence_is_kept_when_the_rest_is_log_text():
    reason = GOOD + " 그 의미를 묻는 것이 가장 적절하다고 판단했다."
    assert friendly_note(reason, "개꿀", DRAFT) == GOOD


def test_a_long_part_is_shortened_so_the_note_fits():
    part = "가나다라마바사아자차카타파하" * 4
    note = friendly_note(LONG, part, DRAFT)
    assert is_friendly_note(note) and note.endswith("먼저 물어볼게요.") and "…" in note


@pytest.mark.parametrize("reason", [None, "", "(reason withheld by the guard)", "(no reason given)"])
def test_no_usable_reason_still_gives_a_note(reason):
    assert is_friendly_note(friendly_note(reason, "개꿀", DRAFT))


# --- the model is asked for it ---------------------------------------------------------------------

def test_the_prompt_and_the_tool_ask_for_a_short_haeyo_note():
    reason = ask_question.SCHEMA["function"]["parameters"]["properties"]["reason"]["description"]
    for text in (prompts.QUESTION, reason):
        assert "해요체" in text and "50자" in text and "물어볼게요" in text
    assert "판단했다" in prompts.QUESTION  # it says what not to write: the analysis voice


# --- the log keeps the full reason; the page shows the note ------------------------------------------

def stage(*replies):
    log = DecisionLog()
    findings = find_overused(DRAFT)
    result = question_stage(FakeModel(*replies), DRAFT, findings, log)
    return result, log


def decision(log):
    return next(e for e in log.entries if e["step"] == "choose_action")


def test_the_full_reason_stays_in_the_log_and_the_note_is_stored_next_to_it():
    _, log = stage(call("ask_question", question="그때 어떤 마음이었나요?", about="개꿀", reason=LONG))
    entry = decision(log)
    assert entry["reason"] == LONG and entry["note"] == "‘개꿀’ 부분이 궁금해서 먼저 물어볼게요."
    assert next(e for e in log.entries if e["step"] == "ask_question")["reason"] == LONG


def test_a_good_reason_from_the_model_is_the_note():
    _, log = stage(call("ask_question", question="그때 어떤 마음이었나요?", about="개꿀", reason=GOOD))
    assert decision(log)["note"] == GOOD and decision(log)["reason"] == GOOD


def test_a_reason_the_guard_withheld_still_gives_a_note():
    reason = "이렇게 써 보세요: 정말 개꿀이었다고 적어요."
    _, log = stage(call("ask_question", question="그때 어떤 마음이었나요?", about="개꿀", reason=reason))
    assert is_friendly_note(decision(log)["note"]) and "써 보세요" not in decision(log)["note"]


def test_the_first_decision_for_the_page_is_the_note():
    _, log = stage(call("ask_question", question="그때 어떤 마음이었나요?", about="개꿀", reason=LONG))
    assert first_decision(log.entries)["reason"] == "‘개꿀’ 부분이 궁금해서 먼저 물어볼게요."


def test_the_page_shows_only_the_note_above_the_question_and_the_log_keeps_the_reason(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="그때 어떤 마음이었나요?", about="개꿀", reason=LONG))
    at = send(start(services), DRAFT)
    shown = walk(at.main, [])
    note = "‘개꿀’ 부분이 궁금해서 먼저 물어볼게요."
    where = next(i for i, v in enumerate(shown) if note in v)
    question = next(i for i, v in enumerate(shown) if v == "그때 어떤 마음이었나요?")
    assert where < question and shown[where].strip("*").strip() == note  # nothing else on that line
    above = "\n".join(shown[:question])
    assert "판단했다" not in above and "먼저 질문하기로 했어요" not in above  # the long reason is not above the question
    assert any(LONG in t.value for t in at.text)  # the expander (decision log) still has the full reason
    assert not re.search(r"[요다]\.\s*[가-힣].*[요다]\.", shown[where])  # one sentence
