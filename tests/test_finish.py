"""User-testing fix 8: "이대로 완료하기". I am the writer, so I can finish even if the judge says 어색해요
(logged as an override). A final screen compares my first draft and my finished text, and the finished
text is saved to my_writing/rewrites/<the draft's date>.md. Tests only ever write to a temp folder."""
from pathlib import Path

from fakes import call
from test_app import DRAFT, fake_services, send, start, suggested, texts

from coach.finish import expressions_used, save_finished_text

FIRST, SECOND = "오늘 몸이 무거웠다.", "누워서 천장만 봤다."
REVISED = f"{FIRST} {SECOND}"


def test_the_finished_text_is_saved_under_the_drafts_date_and_nothing_is_overwritten(tmp_path):
    folder = tmp_path / "my_writing" / "rewrites"
    first = save_finished_text(folder, "2026-12-19", "첫 글")
    assert first == folder / "2026-12-19.md" and first.read_text(encoding="utf-8") == "첫 글"
    second = save_finished_text(folder, "2026-12-19", "둘째 글")  # a second finished draft the same day
    assert second == folder / "2026-12-19-2.md" and first.read_text(encoding="utf-8") == "첫 글"
    assert save_finished_text(None, "2026-12-19", "x") is None  # saving is off


def test_expressions_used_are_found_by_code_in_the_finished_text():
    entries = [{"headword": "발이 넓다", "variants": ["발이 넓다"], "level": "멋드러지게"},
               {"headword": "녹초", "variants": ["녹초"], "level": "어른스럽게"}]
    used = expressions_used("그는 친구가 많아서 발이 넓다.", entries)
    assert [e["headword"] for e in used] == ["발이 넓다"]


def reply(*verdicts):
    return call("report_judgements", results=[
        {"number": n, "natural": ok, "reason": "주어와 끝맺음이 맞지 않아요.",
         "strength": "장면이 보여요.", "to_work_on": "끝맺음을 살펴봐요."}
        for n, ok in enumerate(verdicts, 1)])


def judged_page(tmp_path):
    at, services = suggested(tmp_path, reply(False, True))
    services.rewrites_dir = tmp_path / "my_writing" / "rewrites"
    at.text_area(key="revised_input").input(REVISED).run()
    at.button(key="judge").click().run()
    assert not at.exception
    return at, services


def test_finishing_over_an_awkward_verdict_is_allowed_and_logged_as_an_override(tmp_path):
    at, services = judged_page(tmp_path)
    at.button(key="finish").click().run()
    assert not at.exception
    override = [e for e in services.log.entries if e["decision"] == "overrode judge"]
    assert len(override) == 1 and "1" in override[0]["reason"]
    record = services.store.entries()[0]
    assert record["finished"] and record["overrode_judge"] == 1 and record["revised"] == REVISED


def test_the_final_screen_shows_both_texts_the_counts_and_the_note(tmp_path):
    at, _ = judged_page(tmp_path)
    at.button(key="finish").click().run()
    shown = texts(at)
    assert "완료" in shown and "내 첫 초고" in shown and "완성한 글" in shown
    assert "표현 횟수 변화" in shown and "진짜" in shown and "→" in shown
    assert "어색하다고 했지만" in shown  # the judge's verdict is not hidden
    html = [h.proto.body for h in at.get("html")]
    assert any(FIRST in h and "<mark" in h for h in html)  # changed sentences are marked
    assert any(DRAFT.split(".")[0] in h for h in html)  # the first draft is shown too
    assert not [t for t in at.text_area if t.key == "revised_input"]  # the writing page is replaced


def test_the_finished_text_is_written_to_my_writing_rewrites_with_the_drafts_date(tmp_path):
    at, services = judged_page(tmp_path)
    date = services.store.entries()[0]["created"][:10]
    at.button(key="finish").click().run()
    path = tmp_path / "my_writing" / "rewrites" / f"{date}.md"
    assert path.read_text(encoding="utf-8") == REVISED
    assert str(path.relative_to(tmp_path)) in texts(at) or f"{date}.md" in texts(at)


def test_nothing_is_written_when_saving_is_off(tmp_path):
    at, services = suggested(tmp_path)  # fake_services has no rewrites folder
    at.text_area(key="revised_input").input(REVISED).run()
    at.button(key="finish").click().run()
    assert not at.exception and services.rewrites_dir is None
    assert not (tmp_path / "my_writing").exists()


def test_finishing_without_any_judging_is_a_plain_finish(tmp_path):
    at, services = suggested(tmp_path)
    at.text_area(key="revised_input").input(REVISED).run()
    at.button(key="finish").click().run()
    assert any(e["decision"] == "finished" for e in services.log.entries)
    assert not any(e["decision"] == "overrode judge" for e in services.log.entries)


def test_a_rewrite_without_any_change_cannot_be_finished(tmp_path):
    at, services = suggested(tmp_path)
    at.button(key="finish").click().run()
    assert "final" not in at.session_state and not any(e["step"] == "finish" for e in services.log.entries)


def test_a_new_text_can_be_started_from_the_final_screen(tmp_path):
    at, _ = judged_page(tmp_path)
    at.button(key="finish").click().run()
    at.button(key="new_text").click().run()
    assert not at.exception and at.text_area(key="draft_input").value == "" and "final" not in at.session_state
