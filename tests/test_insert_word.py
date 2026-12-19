"""Bug from the public page: "넣어 보기" failed with "고쳐 쓴 글에서 그 구절을 찾지 못했어요." once I had edited my text.

Reproduced first: draft "진짜 너무 피곤했다.", suggestion for the phrase "진짜 너무 피곤했다". Unedited, the toggle worked
(but the ending was lost: "[발이 넓다]."). After deleting "진짜 너무" the whole phrase was no longer in the box, so the
toggle flipped back off and nothing was inserted.

Now it looks for the word being replaced (its stem, in any conjugation) and replaces only that, keeping its tense and
ending: "피곤했다" -> "[기진맥진했다]", "피곤해서" -> "[기진맥진해서]". If the word is really gone it says so kindly."""
import pytest
from fakes import call
from test_app import fake_services, send, start

from coach.insertion import insert_headword, not_found_text

BOTH = {"진짜", "너무"}


def run(text, headword="기진맥진하다", phrase="진짜 너무 피곤했다", droppable=BOTH, near=0):
    return insert_headword(text, phrase, headword, droppable, near)


# --- the word is found in any conjugation and replaced with the same tense and ending ---------------

def test_unedited_text_keeps_the_tense_and_still_drops_the_overused_intensifiers():
    result = run("진짜 너무 피곤했다.")
    assert (result.text, result.original, result.standing, result.token) == (
        "[기진맥진했다].", "진짜 너무 피곤했다", "[기진맥진했다]", "[기진맥진했다]")


def test_after_deleting_the_intensifiers_the_word_is_still_found():
    result = run("피곤했다.")
    assert (result.text, result.original, result.standing) == ("[기진맥진했다].", "피곤했다", "[기진맥진했다]")


@pytest.mark.parametrize("text, expected, original", [
    ("너무 피곤해서 쓰러졌다.", "너무 [기진맥진해서] 쓰러졌다.", "피곤해서"),
    ("피곤하다.", "[기진맥진하다].", "피곤하다"),
    ("피곤한 하루였다.", "[기진맥진한] 하루였다.", "피곤한"),
    ("피곤했어.", "[기진맥진했어].", "피곤했어"),
    ("피곤하고 졸렸다.", "[기진맥진하고] 졸렸다.", "피곤하고"),
    ("집에 오니 피곤했다. 바로 잤다.", "집에 오니 [기진맥진했다]. 바로 잤다.", "피곤했다"),
])
def test_other_conjugations_of_the_same_word(text, expected, original):
    result = run(text)
    assert result.text == expected and result.original == original


def test_a_verb_that_changed_its_form_is_found_too():
    result = run("음악을 들었고 좋았다.", "감상하다", "음악을 듣고", set())
    assert result.text == "음악을 [감상했고] 좋았다." and result.original == "들었고"


def test_the_whole_phrase_in_my_text_keeps_the_object_and_the_ending():
    result = run("다양한 장르의 음악을 듣고 좋았다.", "감상하다", "음악을 듣고", set())
    assert result.text == "다양한 장르의 음악을 [감상하고] 좋았다."
    assert (result.original, result.standing) == ("음악을 듣고", "음악을 [감상하고]")


def test_an_idiom_is_inflected_as_a_whole():
    assert run("피곤했다.", "발이 넓다").text == "[발이 넓었다]."


def test_a_headword_that_is_not_a_predicate_goes_in_as_it_is():
    assert run("피곤했다.", "가는 날이 장날").text == "[가는 날이 장날]."


# --- only the word is replaced, nothing around it ---------------------------------------------------

def test_a_word_in_front_that_is_left_in_my_text_stays():
    assert run("너무 피곤했다.").text == "너무 [기진맥진했다]."  # the whole phrase is not there: only the word changes
    assert run("진짜 너무 피곤했다.", droppable=set()).text == "진짜 너무 [기진맥진했다]."


def test_with_two_of_the_same_word_the_one_nearest_to_the_original_spot_is_used():
    text = "피곤했다. 그리고 또 피곤했다."
    assert run(text, near=0).text == "[기진맥진했다]. 그리고 또 피곤했다."
    assert run(text, near=text.rfind("피곤했다")).text == "피곤했다. 그리고 또 [기진맥진했다]."


# --- the word is really gone ------------------------------------------------------------------------

def test_a_word_that_is_gone_returns_nothing():
    assert run("힘들었다.") is None and run("") is None and run("진짜 너무 힘들었다.") is None


def test_the_message_for_a_word_that_is_gone_is_kind_and_names_the_word():
    message = not_found_text("진짜 너무 피곤했다")
    assert message == "고쳐 쓴 글에서 ‘피곤했다’에 해당하는 말을 찾지 못했어요. 이미 다른 말로 바꿨나 봐요."
    assert "구절" not in message


# --- on the page ------------------------------------------------------------------------------------

DRAFT = "진짜 너무 피곤했다."


def page(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="그때 어떤 마음이었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 너무 피곤했다"}]))
    at = send(start(services), DRAFT)
    at.text_area(key="answer_input").input("그냥 힘들었어요.")
    at.button(key="suggest").click().run()
    assert not at.exception
    return at


def toggle(at):
    (found,) = [t for t in at.toggle if t.label == "넣어 보기"]
    return found


def box(at):
    return at.text_area(key="revised_input").value


def test_page_unedited_text_inserts_with_the_ending_and_takes_it_back(tmp_path):
    at = page(tmp_path)
    toggle(at).set_value(True).run()
    assert box(at) == "[발이 넓었다]."
    toggle(at).set_value(False).run()
    assert box(at) == DRAFT


def test_page_after_deleting_the_intensifiers_the_insert_works_and_is_undone_exactly(tmp_path):
    at = page(tmp_path)
    at.text_area(key="revised_input").input("피곤했다.").run()
    toggle(at).set_value(True).run()
    assert box(at) == "[발이 넓었다]." and toggle(at).value is True and not at.toast
    toggle(at).set_value(False).run()
    assert box(at) == "피곤했다."  # my own words come back, not the old whole phrase


def test_page_a_rewrite_with_another_conjugation(tmp_path):
    at = page(tmp_path)
    at.text_area(key="revised_input").input("너무 피곤해서 쓰러졌다.").run()
    toggle(at).set_value(True).run()
    assert box(at) == "너무 [발이 넓어서] 쓰러졌다."


def test_page_when_the_word_is_really_gone_it_says_so_kindly_and_changes_nothing(tmp_path):
    at = page(tmp_path)
    at.text_area(key="revised_input").input("힘들었다.").run()
    toggle(at).set_value(True).run()
    assert not at.exception and box(at) == "힘들었다." and toggle(at).value is False
    assert [t.value for t in at.toast] == ["고쳐 쓴 글에서 ‘피곤했다’에 해당하는 말을 찾지 못했어요. 이미 다른 말로 바꿨나 봐요."]
