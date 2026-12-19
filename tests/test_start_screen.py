"""Start screen (E3): the pencil says 안녕! and one button, 오늘의 글 고쳐 보기, opens the page."""
from streamlit.testing.v1 import AppTest

from test_app import APP, start


def fresh():
    return AppTest.from_file(APP, default_timeout=60).run()


def test_the_first_screen_is_the_pencil_saying_안녕_and_one_button():
    at = fresh()
    assert not at.exception
    assert [b.label for b in at.button] == ["오늘의 글 고쳐 보기"]
    assert at.button(key="start_today").label == "오늘의 글 고쳐 보기"
    assert "안녕!" in " ".join(h.proto.body for h in at.get("html"))
    assert not at.text_area  # nothing else yet: no draft box, no prompt button
    assert at.title and at.title[0].value == "WRITING COACH"


def test_the_button_opens_the_writing_page_and_the_greeting_goes_away():
    at = fresh()
    at.button(key="start_today").click().run()
    assert not at.exception
    assert at.text_area(key="draft_input") and at.button(key="send")
    assert not [b for b in at.button if b.key == "start_today"]
    assert not any("안녕!" in h.proto.body for h in at.get("html"))


def test_it_stays_open_on_later_reruns():
    at = fresh()
    at.button(key="start_today").click().run()
    at.run()
    assert at.text_area(key="draft_input")


def test_the_test_helper_opens_the_page_for_the_other_tests():
    assert start().text_area(key="draft_input")
