"""Start-screen fixes 12/19: a two-line title (small kicker above, main title below, matching the proposal's
title), more space before the coach window, a calmer speech bubble, and a tip box that fits its content."""
import re

from streamlit.testing.v1 import AppTest
from test_app import APP, fake_services
from test_design_feedback import rule, walk

from coach import mascot, theme

CSS = theme.CSS.replace(" ", "")


def start_screen(tmp_path):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = fake_services(tmp_path)
    at.run()
    assert not at.exception
    return at


def test_the_title_has_a_small_kicker_above_the_main_title(tmp_path):
    at = start_screen(tmp_path)
    assert [t.value for t in at.title] == ["글쓰기 표현 코치"]
    shown = walk(at.main, [])
    kicker = next(i for i, v in enumerate(shown) if "생각을 깊게 하는" in v)
    title = shown.index("글쓰기 표현 코치")
    assert kicker < title < next(i for i, v in enumerate(shown) if "안녕!" in v)


def test_the_main_title_is_smaller_and_the_kicker_small_and_calm():
    title = float(re.search(r"font-size:([\d.]+)rem", rule(".st-key-title_block h1")).group(1))
    assert title <= 1.8  # the page title elsewhere is 2rem
    kicker = rule(".nc-kicker")
    assert float(re.search(r"font-size:([\d.]+)rem", kicker).group(1)) <= 1.0
    assert "font-weight:700" not in kicker and "color:var(--fg)" in kicker  # lighter, but still readable


def test_there_is_two_to_three_times_the_old_gap_before_the_coach_window():
    gap = float(re.search(r"margin-bottom:([\d.]+)rem", rule(".st-key-title_block")).group(1))
    assert gap >= 2.0  # the gap used to be about 0.8rem


def test_the_speech_bubble_text_is_one_step_smaller_with_less_padding():
    bubble = rule(".nc-greet .nc-bubble")
    assert float(re.search(r"font-size:([\d.]+)rem", bubble).group(1)) == 1.0  # 17px; it was 1.35rem
    top, side = (int(n) for n in re.search(r"padding:(\d+)px (\d+)px", bubble).groups())
    assert top <= 12 and side <= 20  # it was 16px 22px


def test_the_tip_box_fits_its_content_instead_of_a_fixed_box():
    tips = rule(".nc-tips")
    assert "display:grid" in tips and "height:" not in tips.replace("line-height", "").replace("min-height", "")
    assert re.search(r"flex:0 1 auto", tips)
    item = rule(".nc-tip-item")
    assert "grid-area:1/1" in item and "position:absolute" not in item  # all tips stacked: the tallest sets the size
    assert "word-break:keep-all" in tips or "word-break:keep-all" in item
