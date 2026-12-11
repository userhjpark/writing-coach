"""pick_prompt, ask_question, judge_sentence, save_record."""
import json

import pytest

from coach.agent.log import DecisionLog
from coach.tools.ask_question import ask_question
from coach.tools.judge_sentence import expression_used
from coach.tools.pick_prompt import pick_prompt
from coach.tools.save_record import RecordStore

ENTRY = {"target_code": "603249", "headword": "발이 넓다", "headword_raw": "발(이) 넓다[너르다]",
         "variants": ["발이 넓다", "발 넓다", "발이 너르다", "발 너르다"],
         "definition": "사귀어 아는 사람이 많아 활동하는 범위가 넓다.", "examples": ["예문"]}


def prompts_file(tmp_path):
    path = tmp_path / "prompts.json"
    path.write_text(json.dumps([
        {"id": "E01", "category": "emotion", "text": "감정 글감"},
        {"id": "X01", "category": "experience", "text": "경험 글감"},
    ], ensure_ascii=False), encoding="utf-8")
    return path


def test_pick_prompt_chooses_a_category_not_yet_written(tmp_path):
    records = [{"prompt_id": "E01", "category": "emotion", "draft": "좋았다."}]
    result = pick_prompt(records, path=prompts_file(tmp_path))
    assert result["id"] == "X01" and result["reason"] and result["error"] is None


def test_pick_prompt_without_the_file(tmp_path):
    result = pick_prompt([], path=tmp_path / "missing.json")
    assert result["id"] is None and result["error"] and result["reason"]


@pytest.mark.parametrize("content", ["not json", "[]", "{}", '[{"id": "E01"}]'])
def test_pick_prompt_with_a_broken_or_empty_file(tmp_path, content):
    path = tmp_path / "prompts.json"
    path.write_text(content, encoding="utf-8")
    result = pick_prompt([], path=path)
    assert result["id"] is None and result["error"]


def test_pick_prompt_works_with_the_real_file_if_present():
    result = pick_prompt([])
    assert result["text"] or result["error"]


def test_ask_question_accepts_a_question_about_the_draft():
    result = ask_question("누구를 만났나요?", "친구", "누구인지가 빠져 있다", "친구를 만났다.")
    assert result["ok"] and result["question"] == "누구를 만났나요?"


def test_ask_question_needs_a_reason():
    assert not ask_question("누구를 만났나요?", "친구", " ", "친구를 만났다.")["ok"]


@pytest.mark.parametrize("revised, used", [
    ("내 친구는 발이 넓어서 아는 사람이 많다.", True),
    ("그 선배는 발 넓은 사람이다.", True),
    ("내 방은 넓다.", False),
])
def test_expression_use_is_checked_by_code(revised, used):
    assert expression_used(revised, ENTRY) is used


def test_every_log_entry_needs_a_reason(tmp_path):
    with pytest.raises(ValueError):
        DecisionLog().add("step", "decision", "  ")
    log = DecisionLog(tmp_path / "decisions.jsonl")
    log.add("step", "decision", "because")
    assert "because" in (tmp_path / "decisions.jsonl").read_text(encoding="utf-8")


def test_save_record_never_overwrites_the_first_draft(tmp_path):
    store = RecordStore(tmp_path, enabled=True)
    first = store.save_draft("처음 쓴 글", prompt_id="E01", category="emotion", prompt_text="글감")
    store.update(first["id"], revised="고친 글", suggestions=[ENTRY], judgement={"natural": True})
    store.update(first["id"], draft="바꿔치기")
    saved = store.load(first["id"])
    assert saved["draft"] == "처음 쓴 글" and saved["revised"] == "고친 글"
    assert saved["suggestions"][0]["definition"] == ENTRY["definition"]
    assert store.recent_drafts() == ["처음 쓴 글"]


def test_save_record_disabled_writes_nothing(tmp_path):
    store = RecordStore(tmp_path / "records", enabled=False)
    result = store.save_draft("글")
    assert result["saved"] is False and result["reason"]
    assert not (tmp_path / "records").exists()


def test_save_record_ignores_paths_in_ids(tmp_path):
    store = RecordStore(tmp_path, enabled=True)
    assert store.update("../../app", revised="x")["saved"] is False
