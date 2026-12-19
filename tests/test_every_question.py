"""12/19 (user testing): EVERY question the coach shows is free of slang, not only the main one.

Question paths: (1) the main question (ask_question), (2) the question on a per-sentence card (judge_sentence),
(3) the fixed fallback questions, (4) fixed questions in the code and the 글감 data. A model question that repeats
slang is rejected (main: the model asks again; card: the fixed fallback question is shown). One exception, on purpose:
the chat-spelling check ("혹시 '개꿀'을 쓰려던 거예요?") has to name the word the writer typed to confirm it; it is not
a question made by the model and it never shows a word the writer did not write."""
import ast
import json
from pathlib import Path

import pytest
from fakes import FakeModel, call
from test_teaching import DRAFT, ENTRY, OTHER, REVISED, awkward

from coach.agent import guard, loop
from coach.agent.guard import slang_in
from coach.agent.log import DecisionLog
from coach.tools import judge_sentence
from coach.tools.judge_sentence import judge_revision

ROOT = Path(__file__).resolve().parent.parent
SLANGY = "어떤 점이 개꿀이었어요?"
PLAIN = "떡볶이의 어떤 점이 그렇게 좋았어요?"


# --- the helper -------------------------------------------------------------------------------------

def test_slang_is_found_in_a_question_in_any_form():
    assert slang_in(SLANGY) == ["개꿀"]
    assert slang_in("그게 왜 레전드라고 느껴졌나요?") == ["레전드"]
    assert slang_in("대 박이라고 했는데 무슨 뜻인가요?") == []  # a split word is not the word
    assert slang_in("그 순간 '대박'이라는 말이 왜 나왔나요?") == ["대박"]


def test_plain_questions_and_ordinary_words_pass():
    for question in (PLAIN, "이 글에서 가장 전하고 싶은 마음은 무엇인가요?", "찐빵은 어떤 맛이었나요?", "그때 어떤 마음이었나요?"):
        assert slang_in(question) == [], question


def test_extra_words_from_the_writing_count_too():
    assert slang_in("무엇이 갓벽했나요?", extra=["갓벽"]) == ["갓벽"]


# --- (1) the main question ---------------------------------------------------------------------------

def test_the_main_question_path_rejects_slang_even_without_being_told_which():
    from coach.tools import ask_question
    result = ask_question.ask_question(SLANGY, "", "이유", "떡볶이가 맛있었다.")  # no slang list passed
    assert result["ok"] is False and "slang" in result["error"]
    assert ask_question.ask_question(PLAIN, "", "이유", "떡볶이가 맛있었다.")["ok"] is True


# --- (2) the per-sentence card -----------------------------------------------------------------------

def second(*replies):
    log = DecisionLog()
    item = judge_revision(FakeModel(*replies), DRAFT, REVISED, [ENTRY, OTHER], log)["sentences"][1]
    return item, log


def test_a_card_question_that_repeats_slang_is_replaced_by_the_fixed_question_and_logged():
    item, log = second(awkward(question=SLANGY))
    assert item["question"] == judge_sentence.FALLBACK_QUESTION
    assert any(e["decision"] == "question replaced" and "slang" in e["reason"] for e in log.entries)


def test_a_plain_card_question_is_kept():
    item, log = second(awkward(question=PLAIN))
    assert item["question"] == PLAIN and not any(e["decision"] == "question replaced" for e in log.entries)


def test_a_card_question_with_slang_still_in_that_sentence_is_replaced_too():
    revised = "내 친구는 발이 넓다. 어제는 비가 왔다.\n그래서 종일 개꿀 집에서 뒹굴었다."
    reply = call("report_judgements", results=[
        {"number": 1, "natural": True, "reason": "좋아요."},
        {"number": 2, "natural": False, "reason": "서로 맞지 않아요.", "question": "무엇이 개꿀이었나요?"}])
    item = judge_revision(FakeModel(reply), DRAFT, revised, [ENTRY], DecisionLog())["sentences"][1]
    assert item["question"] == judge_sentence.FALLBACK_QUESTION


def test_the_model_is_told_to_ask_in_plain_words_on_the_card_too():
    props = judge_sentence.SCHEMA["function"]["parameters"]["properties"]["results"]["items"]["properties"]
    for text in (judge_sentence.TEACHING, props["question"]["description"]):
        assert "유행어" in text and "쉬운 말" in text


# --- (3) the fixed fallback questions ----------------------------------------------------------------

@pytest.mark.parametrize("question", [loop.FALLBACK_QUESTION, judge_sentence.FALLBACK_QUESTION])
def test_the_fallback_questions_are_plain_and_pass_the_guard(question):
    assert slang_in(question) == [] and guard.check_question(question, "아무 글") is None


# --- (4) every fixed question in the code and in the data --------------------------------------------

def fixed_questions():
    found = []
    files = [*(ROOT / "coach").rglob("*.py"), ROOT / "app.py", *(ROOT / "pages").glob("*.py")]
    for path in files:
        if path.name == "prompts.py":  # the model's instructions and their examples: never shown to the writer
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            # a question shown to the writer is short; long strings are the model's instructions (with examples)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and "?" in node.value \
                    and len(node.value) <= 100 and any("가" <= c <= "힣" for c in node.value):
                found.append((path.name, node.value))
    return found


def test_the_scan_finds_the_fixed_questions_it_should():
    found = {text for _, text in fixed_questions()}
    assert loop.FALLBACK_QUESTION in found and judge_sentence.FALLBACK_QUESTION in found
    assert len(found) >= 6


def test_no_fixed_question_in_the_code_contains_slang():
    bad = [(name, text, slang_in(text)) for name, text in fixed_questions() if slang_in(text)]
    assert bad == []


def test_no_writing_prompt_in_the_data_contains_slang():
    data = json.loads((ROOT / "data" / "prompts.json").read_text(encoding="utf-8"))
    strings = []

    def collect(node):
        if isinstance(node, str):
            strings.append(node)
        elif isinstance(node, dict):
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)
    collect(data)
    assert len(strings) >= 50
    assert [s for s in strings if slang_in(s)] == []


# --- the hint under a slang word is a question too (found 12/19: it was built with an f-string, so the scan missed it) ---

def test_the_hint_for_every_slang_word_is_a_plain_question_without_the_slang():
    from coach.agent.levels import hint_text, is_slang
    from coach.metrics.overused import slang_expressions
    words = sorted(w for w in slang_expressions() if is_slang(w))  # the words whose hint is a question
    assert len(words) >= 15
    for word in words:
        hint = hint_text(word)
        assert slang_in(hint) == [], (word, hint)
        assert hint.endswith("?") and word not in hint.replace("그렇게", ""), (word, hint)
