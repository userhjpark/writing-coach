"""Design fixes 12/19 (dark-mode screenshot): a 낮/밤 switch on every page (the toolbar menu is hidden)."""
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
        assert [t.key for t in at.sidebar.toggle] == ["theme_night"] and not at.main.toggle  # in the sidebar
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
    other = page(RECORD_PAGE, tmp_path, theme_choice="dark")
    assert FORCE_DARK in css_of(other)
    assert [t for t in other.toggle if t.key == "theme_night"][0].value is True


def test_the_switch_sits_in_the_sidebar_not_over_the_toolbar_and_the_page_paints_its_own_paper():
    css = theme.CSS.replace(" ", "")
    block = re.search(r"\.st-key-theme_switch\{([^}]*)\}", css).group(1)
    assert "position:fixed" not in block and "position:absolute" not in block  # no longer over the toolbar icons
    assert "right:" not in block and "top:" not in block
    assert re.search(r'\[data-testid="stSidebar"\]\{[^}]*background-color:var\(--shade\)', css)  # its own blue (plus the paper, 12/20)
    assert re.search(r'\[data-testid="stApp"\][^{]*\{[^}]*background-color:var\(--bg\)', css)


def test_there_is_no_mascot_frame_to_be_opaque_or_to_size(tmp_path):
    at = page(APP, tmp_path)
    assert not at.get("iframe")  # the mascot is part of the page, so no black box and no height to fit


def test_the_dusk_and_the_forced_modes_still_paint_the_page_from_our_variables():
    css = theme.CSS.replace(" ", "")
    assert "--bg-top:light-dark(" in css and "--bg-bottom:light-dark(" in css


def test_the_sidebar_switch_works_as_before(tmp_path):
    at = page(APP, tmp_path)
    at.sidebar.toggle(key="theme_night").set_value(True).run()
    assert FORCE_DARK in css_of(at) and at.session_state["theme_choice"] == "dark"
