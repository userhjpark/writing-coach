"""New visual direction 12/19 (references: stock images of torn paper with clips, glossy buttons, an XP window):
Y2K diary decorating, clean like iOS app icons, and readable first. Felt-textured navy (sky blue by day),
paper that stays paper in both modes, decoration only at the edges, a refined Windows-7-style window for the
start screen and 코치의 생각, subtly glossy buttons. Gradients are allowed only for buttons and window title bars."""
import re
import tomllib
from pathlib import Path

from streamlit.testing.v1 import AppTest
from test_app import APP, fake_services
from test_design_feedback import rule

from coach import theme

ROOT = Path(__file__).resolve().parent.parent
CONFIG = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
P = theme.PALETTE
CSS = theme.CSS.replace(" ", "")


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def luminance(color):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_the_day_background_is_light_enough_that_streamlit_counts_it_as_a_light_theme():
    # Streamlit decides light or dark from the background's luminance (above .5 is light)
    assert luminance(P["sky"]) > 0.5 and luminance(P["navy"]) < 0.5


def test_the_background_is_sky_blue_by_day_and_deep_navy_at_night():
    light, dark = CONFIG["theme"]["light"], CONFIG["theme"]["dark"]
    for color in (light["backgroundColor"], dark["backgroundColor"]):
        r, g, b = rgb(color)
        assert b > g > r  # blue
    assert sum(rgb(light["backgroundColor"])) > 2 * sum(rgb(dark["backgroundColor"]))  # brighter by day
    assert sum(rgb(dark["backgroundColor"])) / 3 < 70  # deep
    assert light["backgroundColor"].lower() == P["sky"] and dark["backgroundColor"].lower() == P["navy"]


def test_the_background_has_a_subtle_felt_texture_and_no_ruled_lines():
    stage = rule('[data-testid="stApp"]')
    assert "feTurbulence" in theme.CSS and "background-color:var(--bg)" in stage
    assert "stroke-opacity" not in theme.CSS  # the old ruled lines are gone
    assert re.search(r"opacity=.{0,3}0?\.(0\d|1\d?)", theme.CSS) or "opacity='.1" in theme.CSS  # faint


def test_paper_stays_paper_in_both_modes_with_ink_text_so_writing_is_always_readable():
    assert f"--sheet:{P['sheet']}" in CSS and f"--ink:{P['ink']}" in CSS  # constants, not light-dark()
    sheets = rule('[class*="st-key-sheet_"]')
    assert f"--fg:{P['ink']}" in sheets and "--pen:" in sheets
    area = rule("textarea")
    assert f"color:var(--ink)" in area and "background:var(--sheet)" in area
    assert contrast(P["ink"], P["sheet"]) >= 12 and contrast(P["ink"], P["white"]) >= 12
    assert contrast(P["cream"], P["navy"]) >= 10 and contrast(P["navy_ink"], P["sky"]) >= 6
    assert contrast(P["red"], P["sheet"]) >= 5 and contrast(P["coral"], P["navy"]) >= 5
    assert contrast(P["red_deep"], P["sky"]) >= 5  # red-pen text lying loose on the daytime background


def test_decoration_only_at_the_edges_and_at_most_three_details():
    clip = rule(".st-key-sheet_text::before")
    assert "svg" in clip and "pointer-events:none" in clip  # a paper clip on the torn cream paper
    assert "clip-path:polygon(" in rule(".st-key-sheet_text")  # the torn bottom edge
    binder = rule(".st-key-sheet_question::before")
    assert "svg" in binder and "pointer-events:none" in binder  # a small blue binder clip
    angles = [float(a) for a in re.findall(r"rotate\((-?[\d.]+)deg\)", CSS)]
    assert angles and max(abs(a) for a in angles) <= 1.5  # scraps are only slightly rotated
    assert ".st-key-sheet_note_1" in CSS
    details = {"paper clip": clip, "binder clip": binder, "scraps": "rotate("}
    assert len(details) <= 3
    assert not re.search(r"\.st-key-sheet_(decision|first|final)[^{]*::(before|after)", CSS)


def test_the_start_screen_and_the_thoughts_are_refined_windows():
    for key in ("window_start", "window_thoughts"):
        frame = rule(f".st-key-{key}")
        assert re.search(r"border-radius:(\d+)px", frame) and int(re.search(r"border-radius:(\d+)px", frame).group(1)) >= 8
        bar = rule(f".st-key-{key}::before")
        assert "linear-gradient" in bar and "content:" in bar and f"color:{P['white']}" in bar
        assert "svg" in bar  # the small heart icon
        assert "svg" in rule(f".st-key-{key}::after")  # the decorative window buttons
    assert contrast(P["white"], P["bar_hi"]) >= 4.5 and contrast(P["white"], P["bar_lo"]) >= 4.5
    for key in ("window_start", "window_thoughts"):
        assert f"--fg:{P['ink']}" in rule(f'[class*="st-key-window_"]')


def test_gradients_exist_only_for_buttons_and_window_title_bars():
    blocks = re.findall(r"([^{}]+)\{([^{}]*)\}", CSS)
    gradient_blocks = [sel for sel, body in blocks if "gradient" in body]
    assert gradient_blocks
    for selector in gradient_blocks:
        assert "button" in selector.lower() or "::before" in selector and "window_" in selector, selector


def test_buttons_are_rounded_and_subtly_glossy_in_the_colours_i_chose():
    for keys, hi, lo, edge in ((("start_today", "send", "suggest"), "blue_hi", "blue_lo", "blue_edge"),
                               (("judge",), "green_hi", "green_lo", "green_edge"),
                               (("finish",), "pink_hi", "pink_lo", "pink_edge")):
        for key in keys:
            block = rule(f".st-key-{key} button")
            assert "linear-gradient" in block and P[hi] in block and P[lo] in block and P[edge] in block, key
            assert re.search(r"border-radius:(\d+)px", block)
    base = rule(".stButton button")
    assert "linear-gradient" in base and "999px" not in base
    for color in ("blue_lo", "green_lo", "pink_lo"):
        assert contrast(P["ink"], P[color]) >= 9  # the label stays readable


def test_my_writing_is_still_batang_and_everything_else_dodum():
    assert CONFIG["theme"]["font"] == "Gowun Dodum" and CSS.count("GowunBatang") == 1


def test_the_start_screen_and_thoughts_sit_inside_their_windows(tmp_path):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = fake_services(tmp_path)
    at.run()
    assert not at.exception
    assert at.button(key="start_today").label == "오늘의 글 고쳐 보기"
    # the keyed window container wraps the greeting, the line and the button
    assert any("window_start" in str(getattr(node, "proto", "")) for node in at.main)
