"""Start screen: one natural sentence made from my records, e.g. "지금까지 글 7편을 썼어요. 고쳐 쓴 글에서는 초고보다 '진짜'가 모두 6번 줄었어요."

The number compares each rewrite with the draft it came from, added up over all saved entries (not the first
entry against the latest one)."""
from fakes import call
from streamlit.testing.v1 import AppTest
from test_app import APP, fake_services

from coach import mascot
from coach.start_line import start_line


def entry(*rows):
    return {"counts": [{"expression": e, "before": b, "after": a} for e, b, a in rows]}


FRIENDLY = "아직 쓴 글이 없어요. 오늘 첫 글을 써 볼까요?"


def test_no_records_shows_a_friendly_sentence_not_zeros():
    assert start_line([]) == FRIENDLY
    assert "0" not in start_line([])


def test_drafts_only_when_nothing_went_down():
    assert start_line([{}] * 8) == "지금까지 글 8편을 썼어요."
    assert start_line([entry(("너무", 1, 3))]) == "지금까지 글 1편을 썼어요."  # an increase is not shown as a gain


def test_the_expression_that_went_down_the_most_in_total_is_named_with_what_was_compared():
    entries = [entry(("너무", 3, 0), ("진짜", 2, 2)), entry(("너무", 2, 2), ("진짜", 4, 3))] + [{}] * 5
    assert start_line(entries) == "지금까지 글 7편을 썼어요. 고쳐 쓴 글에서는 초고보다 '너무'가 모두 3번 줄었어요."


def test_the_number_is_every_rewrite_against_its_own_draft_added_up_not_first_against_latest():
    entries = [entry(("진짜", 5, 4)), entry(("진짜", 1, 1)), entry(("진짜", 3, 0))]  # 1 + 0 + 3
    assert start_line(entries).endswith("'진짜'가 모두 4번 줄었어요.")


def test_the_particle_follows_the_last_sound_of_the_expression():
    def said(word):
        return start_line([entry((word, 2, 0))])
    assert "'진짜'가 모두 2번" in said("진짜")        # no final consonant: 가
    assert "'대박'이 모두 2번" in said("대박")        # final consonant: 이
    assert "'ㅋㅋ' 표현이 모두 2번" in said("ㅋㅋ")   # not a syllable: no guessing, say 표현
    assert "'ok' 표현이 모두 2번" in said("ok")


def test_a_tie_is_broken_by_the_name_so_the_line_does_not_change_on_reload():
    entries = [entry(("진짜", 2, 0), ("너무", 2, 0))]
    assert start_line(entries) == start_line(entries)
    assert "'너무'가 모두 2번" in start_line(entries)


def test_the_start_screen_shows_the_sentence_and_the_new_greeting_and_the_button(tmp_path):
    services = fake_services(tmp_path)
    first = services.store.save_draft("오늘 너무 피곤했다.")["id"]
    services.store.update(first, counts=[{"expression": "너무", "before": 3, "after": 0}])
    services.store.save_draft("둘째 글")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = services
    at.run()
    assert ("지금까지 글 2편을 썼어요. 고쳐 쓴 글에서는 초고보다 '너무'가 모두 3번 줄었어요."
            in [c.value for c in at.caption])
    assert at.button(key="start_today").label == "오늘의 글 고쳐 보기"
    assert "안녕! 오늘도 세 문장만 써 볼까?" in mascot.greeting_html()


def test_the_start_screen_without_records_shows_the_friendly_sentence(tmp_path):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = fake_services(tmp_path)
    at.run()
    assert FRIENDLY in [c.value for c in at.caption]


def test_the_pencil_and_bubble_stay_left_and_only_the_tip_box_is_centered():
    from test_design_feedback import rule
    assert 'class="nc-row nc-start"' in mascot.greeting_html()
    assert "nc-start" not in mascot.mascot_html()
    row = rule(".nc-row.nc-start")
    assert "justify-content:center" not in row  # the pencil and the bubble are not centered
    assert "flex-direction:column" in row and "align-items:flex-start" in row
    tips = rule(".nc-row.nc-start .nc-tips")
    assert "align-self:center" in tips


def test_the_stat_line_is_centered_in_the_start_window_and_only_there():
    from test_design_feedback import rule
    css = rule('.st-key-window_start [data-testid="stCaptionContainer"]')
    assert "text-align:center" in css
    assert "stCaptionContainer" not in mascot.MASCOT_CSS
