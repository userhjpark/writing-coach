"""User-testing fix 7: under each awkward sentence, an edit box "이 문장 다시 쓰기" and a button that
re-judges only that sentence (one call). Editing the box updates the same sentence in the full rewrite."""
from fakes import call
from test_app import suggested

from coach.sentence_edit import refresh_positions, replace_sentence

REVISED = "오늘 몸이 무거웠다. 누워서 천장만 봤다."
FIRST, SECOND = "오늘 몸이 무거웠다.", "누워서 천장만 봤다."
NEW = "오늘은 몸이 천근만근이었다."


def test_replace_sentence_swaps_only_that_sentence_and_prefers_the_one_nearest():
    assert replace_sentence(REVISED, FIRST, NEW) == f"{NEW} {SECOND}"
    twice = "좋았다. 그래서 갔다. 좋았다."
    assert replace_sentence(twice, "좋았다.", "즐거웠다.", near=14) == "좋았다. 그래서 갔다. 즐거웠다."
    assert replace_sentence(REVISED, "없는 문장.", NEW) is None


def test_positions_follow_the_sentences_after_an_edit():
    sentences = [{"sentence": NEW, "start": 0, "end": 5}, {"sentence": SECOND, "start": 11, "end": 19}]
    text = f"{NEW} {SECOND}"
    fixed = refresh_positions(sentences, text)
    assert [text[s["start"]:s["end"]] for s in fixed] == [NEW, SECOND]


def reply(*verdicts):
    return call("report_judgements", results=[
        {"number": n, "natural": ok, "reason": "주어와 끝맺음이 맞지 않아요." if not ok else "자연스러워요.",
         "strength": "장면이 보여요.", "to_work_on": "끝맺음을 살펴봐요."}
        for n, ok in enumerate(verdicts, 1)])


def judged(tmp_path, *more):
    at, services = suggested(tmp_path, reply(False, True), *more)
    at.text_area(key="revised_input").input(REVISED).run()
    at.button(key="judge").click().run()
    assert not at.exception
    return at, services


def test_only_an_awkward_sentence_gets_an_edit_box_prefilled_with_it(tmp_path):
    at, _ = judged(tmp_path)
    assert at.text_area(key="redo_0").value == FIRST and at.text_area(key="redo_0").label == "이 문장 다시 쓰기"
    assert not [t for t in at.text_area if t.key == "redo_1"]  # the natural one has none


def test_editing_the_box_changes_the_same_sentence_in_the_full_rewrite_without_a_model_call(tmp_path):
    at, services = judged(tmp_path)
    before = len(services.model.requests)
    at.text_area(key="redo_0").input(NEW).run()
    assert at.text_area(key="revised_input").value == f"{NEW} {SECOND}"
    assert len(services.model.requests) == before


def test_the_button_judges_only_that_sentence_in_one_call(tmp_path):
    at, services = judged(tmp_path, reply(True))
    at.text_area(key="redo_0").input(NEW).run()
    before = len(services.model.requests)
    assert at.button(key="rejudge_0").label == "이 문장만 다시 판정"
    at.button(key="rejudge_0").click().run()
    assert not at.exception
    assert len(services.model.requests) == before + 1
    sent = "\n".join(str(m["content"]) for m in services.model.requests[-1]["messages"])
    assert NEW in sent and SECOND not in sent  # only that sentence
    assert not [t for t in at.text_area if t.key == "redo_0"]  # it reads naturally now: no box
    assert any("자연스러워요" in s.value for s in at.success)
    assert at.text_area(key="revised_input").value == f"{NEW} {SECOND}"
    assert services.store.entries()[0]["revised"] == f"{NEW} {SECOND}"


def test_a_sentence_still_awkward_keeps_its_box_and_the_button_shows_it_was_sent(tmp_path):
    at, _ = judged(tmp_path, reply(False))
    at.text_area(key="redo_0").input(NEW).run()
    at.button(key="rejudge_0").click().run()
    assert at.button(key="rejudge_0").label == "보냈어요 ✓" and at.button(key="rejudge_0").disabled
    assert at.text_area(key="redo_0").value == NEW
    at.text_area(key="redo_0").input(NEW + " 정말로.").run()
    assert at.button(key="rejudge_0").label == "이 문장만 다시 판정"  # a new edit makes it ready again
