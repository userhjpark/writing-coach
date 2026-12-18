"""Design fixes 12/19 (dark-mode screenshot): a 낮/밤 switch on every page (the toolbar menu is hidden),
a transparent mascot frame, and a frame that is as tall as its content."""
import re
import tomllib
from pathlib import Path

from streamlit.testing.v1 import AppTest
from test_app import APP, fake_services

from coach import mascot, theme

ROOT = Path(__file__).resolve().parent.parent
RECORD_PAGE = str(ROOT / "pages" / "1_내_기록.py")
CONFIG = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))


FORCE_DARK = ':root,[data-testid="stApp"],[data-testid="stSidebar"]{color-scheme:dark'
FORCE_LIGHT = ':root,[data-testid="stApp"],[data-testid="stSidebar"]{color-scheme:light'


def page(path, tmp_path, **state):
    at = AppTest.from_file(path, default_timeout=60)
    at.session_state["services"] = fake_services(tmp_path)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception
    return at


def css_of(at):
    return " ".join(m.value for m in at.markdown if "<style>" in m.value).replace(" ", "")


def test_the_menu_stays_hidden_so_the_switch_is_ours():
    assert CONFIG["client"]["toolbarMode"] == "minimal"


def test_the_mode_is_my_choice_or_else_the_systems():
    assert theme.mode_of(True, "light") == "dark" and theme.mode_of(False, "dark") == "light"
    assert theme.mode_of(None, "dark") == "dark" and theme.mode_of(None, "light") == "light"
    assert theme.mode_of(None, None) == "light"


def test_every_page_has_a_small_night_switch_that_follows_the_system_by_default(tmp_path):
    for path in (APP, RECORD_PAGE):
        at = page(path, tmp_path)
        switch = [t for t in at.toggle if t.key == "theme_night"]
        assert len(switch) == 1 and "밤" in switch[0].label
        assert "color-scheme:dark" not in css_of(at) and "color-scheme:light" not in css_of(at)


def test_choosing_night_or_day_forces_the_colour_scheme_at_once_and_is_kept(tmp_path):
    at = page(APP, tmp_path)
    at.toggle(key="theme_night").set_value(True).run()
    assert FORCE_DARK in css_of(at)
    at.run()  # the next run of the same session keeps it
    assert FORCE_DARK in css_of(at) and at.session_state["theme_night"] is True
    at.toggle(key="theme_night").set_value(False).run()
    assert FORCE_LIGHT in css_of(at)


def test_the_choice_carries_over_to_the_other_page(tmp_path):
    other = page(RECORD_PAGE, tmp_path, theme_night=True)
    assert FORCE_DARK in css_of(other)
    assert [t for t in other.toggle if t.key == "theme_night"][0].value is True


def test_the_switch_sits_at_the_top_right_and_the_page_paints_its_own_paper():
    css = theme.CSS.replace(" ", "")
    block = re.search(r"\.st-key-theme_switch\{([^}]*)\}", css).group(1)
    assert "position:fixed" in block and "top:" in block and "right:" in block
    assert "z-index" in block
    assert re.search(r'\[data-testid="stSidebar"\]\{[^}]*background:var\(--shade\)', css)
    assert re.search(r'\[data-testid="stApp"\][^{]*\{[^}]*background-color:var\(--paper\)', css)


def test_the_mascot_frame_is_transparent_in_both_modes():
    for dark in (False, True):
        for html in (mascot.greeting_html(dark=dark), mascot.mascot_html(dark=dark)):
            compact = html.replace(" ", "")
            assert "background:transparent" in compact
            assert '<metaname="color-scheme"content="light">' in compact  # the frame's own scheme, so no backdrop
            assert "color-scheme:lightdark" not in compact and "prefers-color-scheme" not in compact


def test_the_tip_box_colours_follow_the_mode_given_not_the_system():
    dark, light = mascot.mascot_html(dark=True), mascot.mascot_html(dark=False)
    assert 'class="nc-dark"' in dark.replace(" ", "") or "nc-dark" in dark
    assert "nc-dark" not in re.sub(r"<style>.*?</style>", "", light, flags=re.S)
    assert ".nc-dark .nc-tips" in dark


class Recorder:
    def __init__(self):
        self.calls = []

    def iframe(self, src, height=None, **kwargs):
        self.calls.append(height)

    def empty(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_the_frame_is_as_tall_as_its_content(monkeypatch):
    rec = Recorder()
    monkeypatch.setattr(mascot, "st", rec)
    mascot.show_greeting()
    with mascot.waiting():
        pass
    assert rec.calls == ["content", "content"]
