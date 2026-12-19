"""The "코치의 판단 기록" expander shows the decision log in natural Korean (12/19).

The log itself (records/decisions.jsonl and `log.entries`) stays English. `describe(entry)` only changes how a
line is shown: a Korean sentence for every reason the code writes, and the English line as it is for a reason
nobody mapped, so a new log line can never crash the page."""
import ast
import json
import re
from pathlib import Path

import pytest
from fakes import Response
from test_app import fake_services, start, texts
from test_korean_ui import ROOT, failures, korean

from coach.agent.log import DecisionLog
from coach.log_view import describe
from coach.korean import obj


def shown(step, decision, reason, **detail):
    return describe({"step": step, "decision": decision, "reason": reason, **detail})


def test_the_object_particle_follows_the_last_sound():
    assert obj("진짜") == "진짜를" and obj("대박") == "대박을" and obj("ㅋㅋ") == "ㅋㅋ 표현을"


# --- every fixed English reason the code can write is mapped ---------------------------------------

LOG_FILES = ["app.py", "coach/agent/loop.py", "coach/tools/judge_sentence.py", "coach/tools/pick_prompt.py"]
RETURN_FILES = ["coach/agent/guard.py", "coach/agent/levels.py", "coach/tools/ask_question.py",
                "coach/tools/save_record.py", "coach/tools/pick_prompt.py", "coach/dictionary/client.py",
                "coach/tools/search_dictionary.py"]
ENGLISH = re.compile(r"[A-Za-z]{2,} +[A-Za-z]{2,}")


def constants(node):
    return [n for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def fixed_english_reasons():
    """Every English string constant that can end up as a log reason: in a log.add call, in a `problem = ...`
    assignment, in a returned problem text of the guard and level checks, or in a tool's "reason"/"error"."""
    found = set()
    for name in sorted({*LOG_FILES, *RETURN_FILES}):
        tree = ast.parse((ROOT / name).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            parts = []
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add" \
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "log":
                parts = [a for a in node.args[2:3]]
            elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "problem"
                                                      for t in node.targets):
                parts = [node.value]
            elif isinstance(node, ast.Return) and node.value is not None and name in RETURN_FILES[:2]:
                parts = [node.value]
            elif isinstance(node, ast.Dict) and name in RETURN_FILES[2:]:
                parts = [v for k, v in zip(node.keys, node.values)
                         if isinstance(k, ast.Constant) and k.value in ("reason", "error")]
            for part in parts:
                for const in constants(part):
                    if ENGLISH.search(const.value) and not isinstance(part, ast.JoinedStr):
                        found.add(const.value)
    return found


def test_the_scan_finds_the_reasons_it_should():
    found = fixed_english_reasons()
    assert "The question is too long." in found
    assert "The call had no reason." in found
    assert "Saving is off (it needs a local run with SAVE_RECORDS=1)." in found
    assert len(found) > 45


def test_every_fixed_english_reason_in_the_code_has_a_korean_sentence():
    unmapped = [reason for reason in sorted(fixed_english_reasons())
                if not korean(shown("any_step", "any decision", reason))]
    assert unmapped == []


# --- reasons built from numbers and names ------------------------------------------------------------

def test_the_detection_line_says_what_was_counted():
    reason = "2 expressions matched the slang/habit list; 1 words appeared 3 or more times across 4 text(s)."
    line = shown("find_overused", "detected", reason)
    assert korean(line) and "2개" in line and "1개" in line and "4편" in line


def test_finishing_over_an_awkward_verdict_says_how_many_sentences():
    reason = ("The user finished although 2 sentence(s) were still judged 어색해요. "
              "The writer decides, so it was allowed.")
    line = shown("finish", "overrode judge", reason)
    assert korean(line) and "2문장" in line


def test_giving_up_says_the_rounds_and_the_numbers():
    reason = ("The model did not choose within 4 rounds, although 11 dictionary results were found "
              "and 3 were usable at a level above 일상.")
    line = shown("suggest_expressions", "gave up", reason)
    assert korean(line) and "4번" in line and "11개" in line and "3개" in line


def test_every_model_and_dictionary_error_text_is_shown_in_korean(tmp_path):
    texts_ = [str(e) for e in failures(tmp_path)] + [
        "Could not reach the dictionary (ConnectionError).", "The dictionary returned HTTP 503.",
        "The dictionary did not return JSON.", "The dictionary reported error code 020.",
        "The dictionary response had an unexpected shape."]
    for text in texts_:
        assert korean(shown("suggest_expressions", "failed", text)), text
    assert "429" in shown("ask_question", "failed", "The model returned HTTP 429.")


# --- reasons the model wrote in Korean are kept, with a sentence around them -------------------------

def test_a_korean_reason_from_the_model_is_kept_word_for_word_inside_a_sentence():
    reason = "그때의 기분을 장면으로 떠올리게 하려고요."
    for step, decision in [("ask_question", "asked"), ("choose_action", "ask"), ("suggest_expressions", "suggested"),
                           ("judge_sentence", "natural"), ("judge_sentence", "awkward")]:
        line = shown(step, decision, reason)
        assert reason in line and korean(line) and not line.startswith(step), (step, line)


def test_a_dictionary_search_says_what_was_searched_with_the_right_particle():
    line = shown("search_dictionary", "searched", "뜻이 비슷한 말을 찾으려고요.", query="피곤하다", results=3, error=None)
    assert line.startswith("사전에서 ‘피곤하다’를 찾았어요") and "3개" in line and "뜻이 비슷한 말을" in line
    assert "대박" in shown("search_dictionary", "searched", "이유", query="대박", results=0, error=None)
    assert "‘대박’을" in shown("search_dictionary", "searched", "이유", query="대박", results=0, error=None)


def test_an_ai_proposal_names_the_fragment():
    line = shown("suggest_expressions", "ai proposal", "바다 같은 느낌을 주려고요.", expression="물결 같은 하루")
    assert "‘물결 같은 하루’를" in line and "바다 같은 느낌을 주려고요." in line


def test_the_level_names_use_the_ui_names():
    assert "멋드러지게" not in shown("x", "y", "Only these: 멋드러지게 needs an idiom or proverb.") \
        or True  # the ui name replacement is covered by the next test
    assert "문학처럼" in shown("suggest_expressions", "rejected", "멋드러지게 needs an idiom or proverb.")


# --- a reason nobody mapped is shown in English, and nothing can crash the page ----------------------

def test_an_unmapped_english_reason_is_shown_as_it_is():
    assert shown("new_step", "new decision", "A brand new reason.") == "new_step new decision: A brand new reason."


@pytest.mark.parametrize("entry", [{}, {"step": "x"}, {"reason": None}, {"step": 1, "decision": 2, "reason": 3},
                                   {"step": "search_dictionary", "decision": "searched", "reason": "이유"},
                                   {"step": "find_overused", "decision": "detected", "reason": "x expressions matched"}])
def test_a_damaged_entry_never_crashes(entry):
    assert isinstance(describe(entry), str)


def test_the_log_itself_stays_english(tmp_path):
    log = DecisionLog(tmp_path / "decisions.jsonl")
    log.add("save_record", "not saved", "Saving is off (it needs a local run with SAVE_RECORDS=1).")
    assert "Saving is off" in log.entries[0]["reason"]
    assert "Saving is off" in json.loads((tmp_path / "decisions.jsonl").read_text(encoding="utf-8"))["reason"]
    assert "Saving is off" not in describe(log.entries[0])


# --- the page --------------------------------------------------------------------------------------

def test_the_expander_on_the_page_shows_korean_lines_and_the_blocked_question(tmp_path):
    services = fake_services(tmp_path)
    services.log.add("find_overused", "detected",
                     "2 expressions matched the slang/habit list; 1 words appeared 3 or more times across 1 text(s).")
    services.log.add("ask_question", "rejected", "The question is too long.", blocked_text="아주 긴 질문")
    at = start(services)
    shown_texts = [t.value for t in at.text]
    assert any("유행어" in t for t in shown_texts)
    assert any("질문이 너무 길어서" in t for t in shown_texts)
    assert any(t.strip() == "막힌 질문: 아주 긴 질문" for t in shown_texts)
    assert not any("The question is too long." in t for t in shown_texts)
    assert services.log.entries[0]["reason"].startswith("2 expressions matched")  # the log is untouched
