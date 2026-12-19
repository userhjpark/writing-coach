"""User-testing fix 1: 넣어 보기 replaces only the predicate and keeps objects and adverbs.

Bug: for "음악을 듣고" the whole phrase was replaced, so "장르의 음악을 듣고" became
"장르의 [감상하다]". Only an overused intensifier in front may be dropped."""
from fakes import call
from test_app import fake_services, send, start

from coach.insertion import replace_predicate

DRAFT = "다양한 장르의 음악을 듣고 좋았다. 아침에 노래를 듣고 걸었다. 밤에 라디오를 듣고 잤다."


def test_the_object_stays_and_only_the_predicate_is_replaced():
    assert replace_predicate("음악을 듣고", "감상하다", set()) == ("음악을 [감상하다]", "[감상하다]")


def test_an_adverb_that_is_not_overused_stays():
    assert replace_predicate("천천히 걸어서", "거닐다", {"진짜"})[0] == "천천히 [거닐다]"


def test_an_overused_intensifier_in_front_may_be_dropped():
    assert replace_predicate("진짜 피곤했다", "기진맥진하다", {"진짜"})[0] == "[기진맥진하다]"
    assert replace_predicate("너무 많이 걸었다", "거닐다", {"너무"})[0] == "많이 [거닐다]"


def test_an_intensifier_that_is_not_overused_in_this_draft_stays():
    assert replace_predicate("진짜 피곤했다", "기진맥진하다", set())[0] == "진짜 [기진맥진하다]"


def test_an_overused_noun_or_object_is_never_dropped():
    assert replace_predicate("음악을 듣고", "감상하다", {"음악을"})[0] == "음악을 [감상하다]"


def test_one_word_phrases_and_idioms_work():
    assert replace_predicate("피곤해서", "파김치가 되다", set())[0] == "[파김치가 되다]"


def page(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="어떤 음악이었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "음악을 듣고"}]))
    at = send(start(services), DRAFT)
    at.text_area(key="answer_input").input("새벽에 혼자 들었어요.")
    at.button(key="suggest").click().run()
    assert not at.exception
    return at


def test_on_the_page_the_object_is_kept_and_taking_it_out_restores_my_words(tmp_path):
    at = page(tmp_path)
    (toggle,) = [t for t in at.toggle if t.label == "넣어 보기"]
    toggle.set_value(True).run()
    assert at.text_area(key="revised_input").value.startswith("다양한 장르의 음악을 [발이 넓고] 좋았다.")  # the ending 고 stays
    (toggle,) = [t for t in at.toggle if t.label == "넣어 보기"]
    toggle.set_value(False).run()
    assert at.text_area(key="revised_input").value == DRAFT
