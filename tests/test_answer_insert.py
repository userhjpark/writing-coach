"""12/19 (user testing): my answer to the question never reached my rewrite.

Under the rewrite box, when I have written an answer, the page asks "내 대답을 글에 넣어 볼까요?" with a button
"내 대답 넣어 보기". It adds my answer WORD FOR WORD right after the sentence the question was about (at the end if that
is unclear), highlighted like the other inserts; pressing again takes it out. The coach never rewrites the answer and
makes no model call for this; the hint says to polish it myself afterwards."""
from fakes import call
from test_app import fake_services, send, start

from coach.answer_insert import insert_answer, remove_answer

DRAFT = "진짜 너무 피곤했다. 그래서 일찍 잤다."
ANSWER = "그냥 몸이 무겁고  머리가   멍했어요!"  # spacing and punctuation are mine: they stay


# --- where it goes --------------------------------------------------------------------------------

def test_it_goes_right_after_the_sentence_the_question_was_about():
    result = insert_answer(DRAFT, ANSWER, "진짜 너무 피곤했다", DRAFT)
    assert result.text == f"진짜 너무 피곤했다. {ANSWER} 그래서 일찍 잤다."


def test_the_answer_is_word_for_word_not_rewritten():
    result = insert_answer(DRAFT, ANSWER, "진짜 너무 피곤했다", DRAFT)
    assert ANSWER in result.text and result.answer == ANSWER


def test_the_second_sentence_when_the_question_was_about_it():
    result = insert_answer(DRAFT, "푹 잤어요.", "일찍 잤다", DRAFT)
    assert result.text == "진짜 너무 피곤했다. 그래서 일찍 잤다. 푹 잤어요."


def test_when_it_is_unclear_it_goes_at_the_end():
    for about in ("", "글에 없는 말", None):
        assert insert_answer(DRAFT, "푹 잤어요.", about, DRAFT).text == DRAFT + " 푹 잤어요."


def test_a_sentence_without_a_final_mark_gets_it_at_the_end_of_the_text():
    assert insert_answer("진짜 피곤했다", "푹 잤어요.", "피곤했다", "진짜 피곤했다").text == "진짜 피곤했다 푹 잤어요."


def test_a_line_break_after_the_sentence_is_kept():
    text = "진짜 피곤했다.\n그래서 일찍 잤다."
    assert insert_answer(text, "푹 잤어요.", "진짜 피곤했다", text).text == "진짜 피곤했다. 푹 잤어요.\n그래서 일찍 잤다."


def test_text_that_ends_with_a_line_break_keeps_it_clean():
    assert insert_answer("진짜 피곤했다.\n", "푹 잤어요.", "", "진짜 피곤했다.").text == "진짜 피곤했다.\n푹 잤어요."


def test_the_sentence_is_found_in_my_rewrite_even_after_i_changed_other_words():
    rewrite = "정말 힘들었다. 그래서 일찍 잤다."
    # the question was about 진짜 너무 피곤했다, which I rewrote: the sentence is not found, so it goes at the end
    assert insert_answer(rewrite, "푹 잤어요.", "진짜 너무 피곤했다", DRAFT).text == rewrite + " 푹 잤어요."
    # the part the question was about is still there, so it goes after that sentence
    kept = "진짜 너무 피곤했다. 사실 많이 울었다. 그래서 일찍 잤다."
    assert insert_answer(kept, "푹 잤어요.", "진짜 너무 피곤했다", DRAFT).text.startswith("진짜 너무 피곤했다. 푹 잤어요. 사실")


def test_spaces_around_my_answer_are_trimmed_but_not_inside_it():
    assert insert_answer(DRAFT, "  푹  잤어요.  ", "", DRAFT).text.endswith(" 푹  잤어요.")


def test_an_empty_text_just_holds_the_answer():
    assert insert_answer("", "푹 잤어요.", "", "").text == "푹 잤어요."


# --- taking it out again ------------------------------------------------------------------------------

def test_removing_gives_back_exactly_my_text_even_if_i_edited_around_it():
    put = insert_answer(DRAFT, ANSWER, "진짜 너무 피곤했다", DRAFT)
    assert remove_answer(put.text, put.standing) == DRAFT
    edited = put.text.replace("그래서", "그래서 바로")
    assert remove_answer(edited, put.standing) == "진짜 너무 피곤했다. 그래서 바로 일찍 잤다."


def test_removing_an_answer_i_already_changed_returns_nothing():
    put = insert_answer(DRAFT, ANSWER, "", DRAFT)
    assert remove_answer(put.text.replace("멍했어요", "멍해요"), put.standing) is None


# --- on the page -----------------------------------------------------------------------------------------

def page(tmp_path, answer="그냥 힘들었어요.", about="진짜 너무 피곤했다"):
    services = fake_services(
        tmp_path, call("ask_question", question="그때 어떤 마음이었나요?", about=about, reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 너무 피곤했다"}]))
    at = send(start(services), DRAFT)
    if answer:
        at.text_area(key="answer_input").input(answer)
    at.button(key="suggest").click().run()
    assert not at.exception
    return at, services


def box(at):
    return at.text_area(key="revised_input").value


def captions(at):
    return [c.value for c in at.caption]


def test_nothing_is_offered_when_i_wrote_no_answer(tmp_path):
    at, _ = page(tmp_path, answer="")
    assert not [b for b in at.button if b.key == "insert_answer"]
    assert "내 대답을 글에 넣어 볼까요?" not in [m.value for m in at.markdown]


def test_the_offer_sits_under_the_rewrite_box_with_the_hint(tmp_path):
    at, _ = page(tmp_path)
    labels = []

    def walk(node):
        for child in getattr(node, "children", {}).values():
            labels.append(getattr(child, "label", None) or getattr(child, "value", None))
            walk(child)
    walk(at.main)
    assert labels.index("고쳐 쓴 글") < labels.index("내 대답을 글에 넣어 볼까요?") < labels.index("내 대답 넣어 보기") \
        < labels.index("이대로 완료하기")
    assert "대답을 넣은 뒤 글에 맞게 다듬어 보세요." in captions(at)


def test_pressing_the_button_adds_my_answer_word_for_word_and_highlights_it(tmp_path):
    at, services = page(tmp_path)
    before = len(services.model.requests)
    at.button(key="insert_answer").click().run()
    assert box(at) == "진짜 너무 피곤했다. 그냥 힘들었어요. 그래서 일찍 잤다."
    assert any("<mark" in h.proto.body and "그냥 힘들었어요." in h.proto.body for h in at.get("html"))
    assert len(services.model.requests) == before  # no model call: the coach does not touch my answer


def test_pressing_again_takes_it_out_and_the_label_says_so(tmp_path):
    at, _ = page(tmp_path)
    at.button(key="insert_answer").click().run()
    assert at.button(key="insert_answer").label == "내 대답 빼기"
    at.button(key="insert_answer").click().run()
    assert box(at) == DRAFT and at.button(key="insert_answer").label == "내 대답 넣어 보기"
    assert not any("<mark" in h.proto.body and "그냥 힘들었어요." in h.proto.body for h in at.get("html"))


def test_when_the_question_was_not_about_a_clear_part_it_goes_at_the_end(tmp_path):
    at, _ = page(tmp_path, about="")
    at.button(key="insert_answer").click().run()
    assert box(at) == DRAFT + " 그냥 힘들었어요."


def test_my_other_edits_stay_when_i_add_and_remove_it(tmp_path):
    at, _ = page(tmp_path)
    at.text_area(key="revised_input").input(DRAFT + " 꿈도 꿨다.").run()
    at.button(key="insert_answer").click().run()
    assert box(at).endswith("그래서 일찍 잤다. 꿈도 꿨다.") and "그냥 힘들었어요." in box(at)
    at.button(key="insert_answer").click().run()
    assert box(at) == DRAFT + " 꿈도 꿨다."


def test_if_i_already_changed_the_inserted_answer_removing_it_says_so_kindly_and_changes_nothing(tmp_path):
    at, _ = page(tmp_path)
    at.button(key="insert_answer").click().run()
    mine = box(at).replace("힘들었어요", "지쳤어요")
    at.text_area(key="revised_input").input(mine).run()
    at.button(key="insert_answer").click().run()
    assert not at.exception and box(at) == mine
    assert [t.value for t in at.toast] == ["넣었던 대답을 이미 고치셨네요. 글에서 직접 지워 주세요."]


def test_the_answer_goes_in_even_when_it_is_in_a_different_place_than_the_expression_inserts(tmp_path):
    at, _ = page(tmp_path)
    at.button(key="insert_answer").click().run()
    (toggle,) = [t for t in at.toggle if t.label == "넣어 보기"]
    toggle.set_value(True).run()
    assert box(at) == "[발이 넓었다]. 그냥 힘들었어요. 그래서 일찍 잤다."
