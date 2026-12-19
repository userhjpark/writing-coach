"""Bug (12/20): in a per-sentence card I edited the small "이 문장 다시 쓰기" box and pressed "이 문장만 다시 판정";
the toast "고쳐 쓴 글에서 그 문장을 찾지 못했어요." appeared because the sentence was looked up in the main rewrite box.
Now the small box is the source: exactly its text is judged, and it replaces the old sentence in the main box so both
stay in sync. Editing the main box instead keeps working."""
from fakes import call
from test_sentence_edit import FIRST, NEW, SECOND, judged

MAIN_NEW = "오늘은 하루 종일 몸이 무거웠다."


def verdict(ok=True, reason="주어와 끝맺음이 잘 맞아요."):
    return call("report_judgements", results=[{"number": 1, "natural": ok, "reason": reason,
                                               "strength": "", "to_work_on": ""}])


def toasts(at):
    return [t.value for t in at.toast]


def test_small_box_edit_after_the_main_box_was_edited_shows_no_toast(tmp_path):
    at, _ = judged(tmp_path)
    at.text_area(key="revised_input").input(f"{MAIN_NEW} {SECOND}").run()  # the old sentence is gone from the main box
    at.text_area(key="redo_0").input(NEW).run()
    assert not at.exception and not toasts(at)
    assert "고쳐 쓴 글에서 그 문장을 찾지 못했어요." not in toasts(at)


def test_the_small_box_text_is_judged_and_replaces_the_sentence_in_the_main_box(tmp_path):
    at, services = judged(tmp_path, verdict())
    at.text_area(key="revised_input").input(f"{MAIN_NEW} {SECOND}").run()
    at.text_area(key="redo_0").input(NEW).run()
    before = len(services.model.requests)
    at.button(key="rejudge_0").click().run()
    assert not at.exception and len(services.model.requests) == before + 1
    sent = "\n".join(str(m["content"]) for m in services.model.requests[-1]["messages"])
    assert NEW in sent and MAIN_NEW not in sent and SECOND not in sent
    assert at.text_area(key="revised_input").value == f"{NEW} {SECOND}"  # both stay in sync
    assert services.store.entries()[0]["revised"] == f"{NEW} {SECOND}"
    assert not toasts(at) and not [e for e in at.error]


def test_small_box_edit_without_touching_the_main_box_still_syncs_and_judges_it(tmp_path):
    at, services = judged(tmp_path, verdict())
    at.text_area(key="redo_0").input(NEW).run()
    assert at.text_area(key="revised_input").value == f"{NEW} {SECOND}"
    at.button(key="rejudge_0").click().run()
    sent = "\n".join(str(m["content"]) for m in services.model.requests[-1]["messages"])
    assert NEW in sent and FIRST not in sent


def test_editing_the_main_box_instead_still_works(tmp_path):
    at, services = judged(tmp_path, verdict())
    at.text_area(key="revised_input").input(f"{MAIN_NEW} {SECOND}").run()
    at.button(key="rejudge_0").click().run()
    assert not at.exception and not toasts(at) and not [e for e in at.error]
    sent = "\n".join(str(m["content"]) for m in services.model.requests[-1]["messages"])
    assert MAIN_NEW in sent and FIRST not in sent
    assert at.text_area(key="revised_input").value == f"{MAIN_NEW} {SECOND}"
