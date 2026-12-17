"""I judge the 30 items myself in the terminal: 1 = 괜찮음, 2 = 과함. Nothing here calls a model."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from r3_judge_me import judge  # noqa: E402

ITEMS = {"items": [
    {"id": f"i{n:02d}", "level": "일상", "situation": "친구 카톡", "sentence": f"문장 {n}",
     "expression": "표현", "target_code": "1", "meaning": "뜻", "example": "예문"}
    for n in range(1, 4)
]}


def feed(*answers):
    answers = list(answers)
    return lambda prompt="": answers.pop(0)


def run(tmp_path, *answers, items=ITEMS):
    out = tmp_path / "r3_mine.json"
    printed = []
    judge(items, out, ask=feed(*answers), show=printed.append)
    return out, printed


def test_one_and_two_become_the_two_labels(tmp_path):
    out, _ = run(tmp_path, "1", "2", "1")
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["answers"] == {"i01": "괜찮음", "i02": "과함", "i03": "괜찮음"}


def test_other_input_is_asked_again(tmp_path):
    out, _ = run(tmp_path, "3", "", "x", "1", "1", "2")
    assert json.loads(out.read_text(encoding="utf-8"))["answers"]["i01"] == "괜찮음"


def test_each_item_is_shown_with_level_sentence_and_expression(tmp_path):
    _, printed = run(tmp_path, "1", "1", "1")
    text = "\n".join(printed)
    assert "일상" in text and "문장 1" in text and "표현" in text and "1/3" in text


def test_answers_are_saved_after_every_item_and_a_stop_can_resume(tmp_path):
    out = tmp_path / "r3_mine.json"
    answers = ["1", "2"]

    def ask(prompt=""):
        if not answers:
            raise KeyboardInterrupt
        return answers.pop(0)

    with pytest.raises(KeyboardInterrupt):
        judge(ITEMS, out, ask=ask, show=lambda s: None)
    assert json.loads(out.read_text(encoding="utf-8"))["answers"] == {"i01": "괜찮음", "i02": "과함"}

    judge(ITEMS, out, ask=feed("1"), show=lambda s: None)  # only the third is asked
    assert len(json.loads(out.read_text(encoding="utf-8"))["answers"]) == 3


def test_a_finished_file_is_never_changed(tmp_path):
    out, _ = run(tmp_path, "1", "1", "1")
    before = out.read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        judge(ITEMS, out, ask=feed("2"), show=lambda s: None)
    assert out.read_text(encoding="utf-8") == before


def test_the_items_are_not_changed_between_sessions(tmp_path):
    out = tmp_path / "r3_mine.json"
    out.write_text(json.dumps({"items_sha256": "different", "answers": {"i01": "과함"}}), encoding="utf-8")
    with pytest.raises(SystemExit):
        judge(ITEMS, out, ask=feed("1"), show=lambda s: None)
