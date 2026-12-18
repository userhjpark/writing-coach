"""Start screen: one small line made from my records, e.g. "쓴 글 8편, '너무' 3번 줄었어요"."""
from fakes import call
from streamlit.testing.v1 import AppTest
from test_app import APP, fake_services

from coach import mascot
from coach.start_line import start_line


def entry(*rows):
    return {"counts": [{"expression": e, "before": b, "after": a} for e, b, a in rows]}


def test_no_records_no_line():
    assert start_line([]) is None


def test_drafts_only_when_nothing_went_down():
    assert start_line([{}] * 8) == "쓴 글 8편"
    assert start_line([entry(("너무", 1, 3))]) == "쓴 글 1편"  # an increase is not shown as a gain


def test_the_expression_that_went_down_the_most_in_total_is_named():
    entries = [entry(("너무", 3, 0), ("진짜", 2, 2)), entry(("너무", 2, 2), ("진짜", 4, 3))] + [{}] * 6
    assert start_line(entries) == "쓴 글 8편, '너무' 3번 줄었어요"


def test_a_tie_is_broken_by_the_name_so_the_line_does_not_change_on_reload():
    entries = [entry(("진짜", 2, 0), ("너무", 2, 0))]
    assert start_line(entries) == start_line(entries) == "쓴 글 1편, '너무' 2번 줄었어요"


def test_the_start_screen_shows_the_line_and_the_new_greeting_and_the_button(tmp_path):
    services = fake_services(tmp_path)
    first = services.store.save_draft("오늘 너무 피곤했다.")["id"]
    services.store.update(first, counts=[{"expression": "너무", "before": 3, "after": 0}])
    services.store.save_draft("둘째 글")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = services
    at.run()
    assert "쓴 글 2편, '너무' 3번 줄었어요" in [c.value for c in at.caption]
    assert at.button(key="start_today").label == "오늘의 글 고쳐 보기"
    assert "안녕! 오늘도 세 문장만 써 볼까?" in mascot.greeting_html()


def test_the_start_screen_has_no_line_without_records(tmp_path):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = fake_services(tmp_path)
    at.run()
    assert not [c for c in at.caption if "쓴 글" in c.value]
