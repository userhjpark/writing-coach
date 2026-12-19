"""12/20 (user testing, reproduced with the real flow): I rewrote the awkward sentence in the main rewrite box (pasting the
coach's example line) and pressed "이 문장만 다시 판정". The button turned to "보냈어요 ✓" but the card still showed the old
sentence, verdict and reasons, and "쓴 표현: 압권". Cause: the small box still held the OLD sentence, and the button judged
that. Now the sentence is judged as it stands in the rewrite box, and the card updates in place: new sentence, new
verdict, new reasons, new "쓴 표현". Still awkward: "다시 봤는데 아직 조금 어색해요." with the new reason, and from the
second try "이대로 완료해도 괜찮아요. 마지막 결정은 내가 해요." Natural: "자연스러워요." and no edit box. A failed call says
why, in Korean."""
from fakes import call
from test_sentence_edit import FIRST, NEW, REVISED, SECOND, judged, reply

from coach.agent.model import LimitError
from coach.sentence_edit import current_sentence

STILL = "다시 봤는데 아직 조금 어색해요."
FINISH = "이대로 완료해도 괜찮아요. 마지막 결정은 내가 해요."
DRAFT_TEXT = "오늘 몸이 무거웠다 누워서 천장만 봤다"


def texts(at):
    return [e.value for kind in (at.markdown, at.text, at.warning, at.success, at.info, at.caption) for e in kind]


def verdict(number, ok, reason):
    return {"number": number, "natural": ok, "reason": reason, "strength": "", "to_work_on": ""}


# --- which sentence is judged ----------------------------------------------------------------------------------

def item(sentence=FIRST, start=0):
    return {"sentence": sentence, "start": start, "end": start + len(sentence), "original": "오늘 몸이 무거웠다"}


def test_the_sentence_is_found_unchanged_when_the_main_box_still_has_it():
    assert current_sentence(REVISED, DRAFT_TEXT, item(), []) == FIRST


def test_when_the_main_box_was_edited_the_changed_sentence_in_its_place_is_judged():
    box = f"{NEW} {SECOND}"
    assert current_sentence(box, DRAFT_TEXT, item(), [FIRST, SECOND]) == NEW


def test_a_sentence_held_by_another_card_is_never_taken():
    box = f"{NEW} {SECOND}"
    assert current_sentence(box, DRAFT_TEXT, item(), [FIRST, NEW]) is None or \
        current_sentence(box, DRAFT_TEXT, item(), [FIRST, NEW]) != NEW


def test_nothing_found_returns_none():
    assert current_sentence("", DRAFT_TEXT, item(), [FIRST]) is None


# --- on the page --------------------------------------------------------------------------------------------------

def test_editing_the_main_box_then_pressing_the_button_judges_the_new_sentence_and_updates_the_card(tmp_path):
    at, services = judged(tmp_path, call("report_judgements", results=[verdict(1, True, "주어와 끝맺음이 잘 맞아요.")]))
    at.text_area(key="revised_input").input(f"{NEW} {SECOND}").run()  # the main box, not the small one
    before = len(services.model.requests)
    at.button(key="rejudge_0").click().run()
    assert not at.exception and len(services.model.requests) == before + 1
    sent = "\n".join(str(m["content"]) for m in services.model.requests[-1]["messages"])
    assert NEW in sent and FIRST not in sent
    shown = texts(at)
    assert NEW in shown and "주어와 끝맺음이 잘 맞아요." in shown and "자연스러워요." in shown
    assert FIRST not in shown and "주어와 끝맺음이 맞지 않아요." not in shown  # the old verdict's reason is gone
    assert not [t for t in at.text_area if t.key == "redo_0"]  # natural: the edit box is gone
    assert any(c.startswith("쓴 표현: ") for c in texts(at))


def test_the_card_never_keeps_the_used_expression_of_the_old_sentence(tmp_path):
    at, services = judged(tmp_path, call("report_judgements", results=[verdict(1, True, "좋아요.")]))
    from coach.tools.judge_sentence import expression_used  # noqa: F401  (the card's 쓴 표현 is computed from the new sentence)
    at.text_area(key="revised_input").input(f"{NEW} {SECOND}").run()
    at.button(key="rejudge_0").click().run()
    used = [c for c in texts(at) if c.startswith("쓴 표현: ")]
    assert used and all("없음" in u for u in used[:1])


def test_still_awkward_says_so_with_the_new_reason_and_the_finish_line_comes_from_the_second_try(tmp_path):
    at, _ = judged(tmp_path,
                   call("report_judgements", results=[verdict(1, False, "새 이유: 끝맺음이 아직 어색해요.")]),
                   call("report_judgements", results=[verdict(1, False, "둘째 이유: 주어가 빠졌어요.")]))
    at.text_area(key="revised_input").input(f"{NEW} {SECOND}").run()
    at.button(key="rejudge_0").click().run()
    shown = texts(at)
    assert STILL in shown and "새 이유: 끝맺음이 아직 어색해요." in shown and FINISH not in shown
    assert "조금 어색해요. 다시 써 볼까요?" not in shown
    assert at.text_area(key="redo_0").value == NEW  # the small box now holds the sentence that was judged
    at.text_area(key="redo_0").input(NEW + " 정말로.").run()
    at.button(key="rejudge_0").click().run()
    shown = texts(at)
    assert STILL in shown and "둘째 이유: 주어가 빠졌어요." in shown and FINISH in shown and "새 이유: 끝맺음이 아직 어색해요." not in shown


def test_a_failed_call_says_why_and_changes_nothing(tmp_path):
    at, services = judged(tmp_path)

    def refuse(messages, tools):
        raise LimitError("limit", ko="이번 방문에서 코치를 부를 수 있는 횟수를 다 썼어요. 새로고침하면 다시 쓸 수 있어요.")
    services.model.complete = refuse
    at.text_area(key="revised_input").input(f"{NEW} {SECOND}").run()
    at.button(key="rejudge_0").click().run()
    assert not at.exception
    assert "이번 방문에서 코치를 부를 수 있는 횟수를 다 썼어요. 새로고침하면 다시 쓸 수 있어요." in [e.value for e in at.error]
    assert at.button(key="rejudge_0").label == "이 문장만 다시 판정"  # not marked as sent
    assert "주어와 끝맺음이 맞지 않아요." in texts(at)  # the old card is still there, honestly
