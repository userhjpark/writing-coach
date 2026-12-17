"""Chat-style spelling (ㅅ for ㅆ): a separate check that asks first and never changes the text.

Added after R2 was scored (R2 stays 95.2%). find_overused, the slang list, and eval_r2 are
not touched and must not depend on this module.
"""
from pathlib import Path

from coach.metrics.chat_spelling import apply_answers, find_spelling_candidates, question
from coach.metrics.overused import find_overused

ROOT = Path(__file__).resolve().parent.parent


def test_a_word_that_is_slang_after_swapping_ss_for_s_becomes_a_candidate():
    text = "오늘 미쳣다 진짜 피곤했다"
    (candidate,) = find_spelling_candidates(text)
    assert candidate["written"] == "미쳣다" and candidate["intended"] == "미쳤다"
    assert candidate["expression"] == "미쳤다"
    assert text[candidate["start"]:candidate["end"]] == "미쳣다"


def test_the_question_names_the_intended_word():
    (candidate,) = find_spelling_candidates("오늘 미쳣다")
    assert question(candidate) == "혹시 '미쳤다'를 쓰려던 거예요?"


def test_the_particle_follows_the_last_sound():
    assert question({"intended": "대박"}) == "혹시 '대박'을 쓰려던 거예요?"
    assert question({"intended": "미쳤다"}) == "혹시 '미쳤다'를 쓰려던 거예요?"


def test_other_endings_and_unspaced_words_work():
    (a,) = find_spelling_candidates("그건 미쳣어")
    assert a["intended"] == "미쳤어"
    (b,) = find_spelling_candidates("오늘 폼미쳣다")
    assert b["intended"] == "폼미쳤다"


def test_a_word_the_detector_already_finds_is_not_asked_about():
    assert find_spelling_candidates("오늘 미쳤다") == []


def test_words_that_are_not_slang_after_the_swap_are_left_alone():
    assert find_spelling_candidates("햇다 잇엇다 옷을 샀다") == []
    assert find_spelling_candidates("영향을 미쳣다") == []  # the 'reach' verb is not slang


def test_the_original_detector_is_unchanged_and_does_not_know_this_module():
    assert find_overused("오늘 미쳣다")["items"] == []
    for name in ("coach/metrics/overused.py", "scripts/eval_r2.py", "data/slang.json"):
        assert "chat_spelling" not in (ROOT / name).read_text(encoding="utf-8")


def findings_for(text):
    return find_overused(text)


def test_yes_treats_the_word_as_that_slang_and_the_text_is_not_changed():
    text = "오늘 미쳣다 진짜 피곤했다"
    base = findings_for(text)
    candidates = find_spelling_candidates(text)
    start = candidates[0]["start"]
    result = apply_answers(base, candidates, {f"{start}": "yes"})
    added = [i for i in result["items"] if i["expression"] == "미쳤다"]
    assert len(added) == 1 and added[0]["type"] == "slang" and added[0]["count"] == 1
    assert added[0]["positions"] == [[start, candidates[0]["end"]]]
    assert [i["positions"][0][0] for i in result["items"]] == sorted(i["positions"][0][0] for i in result["items"])
    assert base["items"] == findings_for(text)["items"]  # the input is not modified


def test_no_or_no_answer_changes_nothing():
    text = "오늘 미쳣다"
    base = findings_for(text)
    candidates = find_spelling_candidates(text)
    start = candidates[0]["start"]
    assert apply_answers(base, candidates, {f"{start}": "no"})["items"] == base["items"]
    assert apply_answers(base, candidates, {})["items"] == base["items"]


def test_yes_joins_an_existing_item_of_the_same_slang():
    text = "미쳤다 그리고 미쳣다"
    base = findings_for(text)
    candidates = find_spelling_candidates(text)
    result = apply_answers(base, candidates, {f"{candidates[0]['start']}": "yes"})
    (item,) = [i for i in result["items"] if i["expression"] == "미쳤다"]
    assert item["count"] == 2 and len(item["positions"]) == 2
