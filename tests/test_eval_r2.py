"""eval_r2.py: detection rate against my answer key. It prints totals only."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from eval_r2 import answers_path, evaluate, main  # noqa: E402

TEXT1 = "오늘 진짜 피곤했다. 학교에서 발표를 했다."
TEXT2 = "내일은 도서관에서 과제를 끝낸다."
POSTS = {"bundles": [{"bundle_id": "b1", "posts": [
    {"post_id": "t01", "day": 1, "text": TEXT1}, {"post_id": "t02", "day": 2, "text": TEXT2}]}]}


def mark(text, surface, kind="slang"):
    start = text.index(surface)
    return {"surface": surface, "type": kind, "start": start, "end": start + len(surface), "nth": 1}


def answers_doc(marks1, marks2=(), checked=True):
    return {"bundles": [{"bundle_id": "b1", "posts": [
        {"post_id": "t01", "checked": checked, "marks": list(marks1)},
        {"post_id": "t02", "checked": checked, "marks": list(marks2)}]}]}


def test_a_detection_that_overlaps_a_mark_of_the_same_type_is_found():
    result = evaluate(POSTS, answers_doc([mark(TEXT1, "진짜")]))
    assert (result["marked"], result["found"], result["percent"], result["false_hits"]) == (1, 1, 100.0, 0)
    assert result["passed"] is True


def test_the_type_must_match():
    result = evaluate(POSTS, answers_doc([mark(TEXT1, "진짜", "repeat")]))
    assert result["found"] == 0 and result["passed"] is False


def test_a_missed_mark_lowers_the_rate_and_below_90_fails():
    marks = [mark(TEXT1, "진짜"), mark(TEXT1, "발표", "repeat")]
    result = evaluate(POSTS, answers_doc(marks))
    assert result["marked"] == 2 and result["found"] == 1 and result["percent"] == 50.0
    assert result["passed"] is False


def test_detections_without_a_mark_are_counted_as_false_hits_but_do_not_decide_the_pass():
    result = evaluate(POSTS, answers_doc([]))
    assert result["marked"] == 0 and result["false_hits"] >= 1


def test_repeats_are_counted_across_the_posts_of_a_bundle_only():
    posts = {"bundles": [
        {"bundle_id": "b1", "posts": [{"post_id": "t01", "day": 1, "text": "학교에서 발표를 했다."},
                                      {"post_id": "t02", "day": 2, "text": "발표 자료를 만들었다."},
                                      {"post_id": "t03", "day": 3, "text": "발표가 끝났다."}]},
        {"bundle_id": "b2", "posts": [{"post_id": "t04", "day": 1, "text": "발표를 준비했다."}]}]}
    answers = {"bundles": [
        {"bundle_id": "b1", "posts": [
            {"post_id": "t01", "checked": True, "marks": [mark("학교에서 발표를 했다.", "발표", "repeat")]},
            {"post_id": "t02", "checked": True, "marks": []},
            {"post_id": "t03", "checked": True, "marks": []}]},
        {"bundle_id": "b2", "posts": [{"post_id": "t04", "checked": True, "marks": []}]}]}
    result = evaluate(posts, answers)
    assert result["found"] == 1 and result["false_hits"] == 2  # the 발표 in t02 and t03


def write_files(tmp_path, doc, hash_of=None):
    path = tmp_path / "answers.json"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    sha = tmp_path / "answers.sha256"
    sha.write_text(f"{hash_of or digest}  marking.txt\n{hash_of or digest}  answers.json\n", encoding="utf-8")
    posts = tmp_path / "posts.json"
    posts.write_text(json.dumps(POSTS, ensure_ascii=False), encoding="utf-8")
    return path, sha, posts


def run(tmp_path, doc, **kwargs):
    path, sha, posts = write_files(tmp_path, doc, **kwargs)
    lines = []
    main(["--answers", str(path), "--sha", str(sha), "--posts", str(posts)], out=lines.append)
    return "\n".join(lines)


def test_prints_totals_only(tmp_path):
    text = run(tmp_path, answers_doc([mark(TEXT1, "진짜")]))
    assert "PASS" in text and "100" in text
    assert "진짜" not in text and "t01" not in text and "b1" not in text


def test_a_changed_answer_file_is_not_scored(tmp_path):
    with pytest.raises(SystemExit) as stop:
        run(tmp_path, answers_doc([mark(TEXT1, "진짜")]), hash_of="0" * 64)
    assert "hash" in str(stop.value).lower() and "진짜" not in str(stop.value)


def test_unfinished_marking_is_not_scored(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path, answers_doc([mark(TEXT1, "진짜")], checked=False))


def test_the_answer_path_comes_from_the_argument_or_the_local_config(tmp_path):
    config = tmp_path / ".score_answers"
    config.write_text(f"{tmp_path / 'a.json'}\n", encoding="utf-8")
    assert answers_path(None, config) == tmp_path / "a.json"
    assert answers_path("x.json", config) == Path("x.json")
    with pytest.raises(SystemExit):
        answers_path(None, tmp_path / "missing")
