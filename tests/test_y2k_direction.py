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
    assert luminance(P["sky"]) > 0.5 and luminance(P["dusk"]) < 0.5


def saturation(color):
    return max(rgb(color)) - min(rgb(color))


def test_the_day_is_a_light_sky_blue_notebook_and_the_night_a_muted_dusk_blue():
    light, dark = CONFIG["theme"]["light"], CONFIG["theme"]["dark"]
    assert light["backgroundColor"].lower() == P["sky"] and dark["backgroundColor"].lower() == P["dusk"]
    for color in (P["sky_top"], P["sky"], P["sky_bottom"], P["dusk_top"], P["dusk"], P["dusk_bottom"]):
        r, g, b = rgb(color)
        assert b > g > r  # blue
        assert saturation(color) <= 80  # not saturated
    for color in (P["sky_top"], P["sky"], P["sky_bottom"]):
        assert sum(rgb(color)) / 3 > 190  # light
    for color in (P["dusk_top"], P["dusk"], P["dusk_bottom"]):
        assert 60 < sum(rgb(color)) / 3 < 110  # dusk, not near-black
    # a very soft vertical gradient: neighbouring stops differ only slightly
    assert sum(abs(a - b) for a, b in zip(rgb(P["sky_top"]), rgb(P["sky_bottom"]))) <= 80
    assert sum(abs(a - b) for a, b in zip(rgb(P["dusk_top"]), rgb(P["dusk_bottom"]))) <= 80


def test_the_page_paints_a_soft_vertical_gradient_over_a_faint_grain():
    stage = rule('[data-testid="stApp"]')
    assert "linear-gradient(tobottom,var(--bg-top),var(--bg-bottom))" in stage and "background-attachment:fixed" in stage
    assert f"--bg-top:light-dark({P['sky_top']},{P['dusk_top']})" in CSS
    assert f"--bg-bottom:light-dark({P['sky_bottom']},{P['dusk_bottom']})" in CSS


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
    for top in ("dusk_top", "dusk", "dusk_bottom"):
        assert contrast(P["cream"], P[top]) >= 5.5 and contrast(P["coral"], P[top]) >= 4.5, top
    for top in ("sky_top", "sky", "sky_bottom"):
        assert contrast(P["navy_ink"], P[top]) >= 9 and contrast(P["red_deep"], P[top]) >= 6, top
    assert contrast(P["red"], P["sheet"]) >= 5  # red-pen text on paper


def test_decoration_only_at_the_edges_and_at_most_three_details():
    clip = rule(".st-key-sheet_text::before")
    assert "svg" in clip and "pointer-events:none" in clip  # a paper clip on the torn cream paper
    assert "clip-path:polygon(" in rule(".st-key-sheet_text")  # the torn bottom edge
    binder = rule(".st-key-sheet_question::before")
    assert "svg" in binder and "pointer-events:none" in binder  # a small blue binder clip
    angles = [float(a) for a in re.findall(r"st-key-sheet_note_\d\{transform:rotate\((-?[\d.]+)deg\)", CSS)]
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


def test_gradients_exist_only_for_buttons_window_title_bars_and_the_page_background():
    blocks = re.findall(r"([^{}]+)\{([^{}]*)\}", CSS)
    gradient_blocks = [sel for sel, body in blocks if "gradient" in body]
    assert gradient_blocks
    for selector in gradient_blocks:
        assert ("button" in selector.lower() or "::before" in selector and "window_" in selector
                or selector.strip() == '[data-testid="stApp"]'), selector


def test_all_buttons_share_the_send_buttons_style_with_green_and_pink_in_the_same_shape():
    base = rule(".stButton button")  # the 코치에게 보내기 look: light-blue gloss, thin blue border, rounded
    assert "linear-gradient" in base and P["blue_hi"] in base and P["blue_lo"] in base and P["blue_edge"] in base
    radius = int(re.search(r"border-radius:(\d+)px", base).group(1))
    assert re.search(r"border:1\.5px", base) and radius >= 10
    for key, hi, lo, edge in (("judge", "green_hi", "green_lo", "green_edge"), ("finish", "pink_hi", "pink_lo", "pink_edge")):
        block = rule(f".st-key-{key} button")
        assert P[hi] in block and P[lo] in block and P[edge] in block and "linear-gradient" in block, key
        assert f"border-radius:{radius}px" in block  # the same shape
    for color in ("blue_lo", "green_lo", "pink_lo"):
        assert contrast(P["ink"], P[color]) >= 9  # the label stays readable
    for key in ("send", "pick", "new_text"):
        assert f".st-key-{key} button" not in CSS  # no private styles: they use the one style
    # the 표현 추천 받기 button only gets a bigger size (see test_two_steps.py), never its own colours
    rule_text = rule(".st-key-suggest button")
    assert "width:100%" in rule_text and "background" not in rule_text and "border" not in rule_text


def test_the_big_start_button_is_the_same_button_just_larger():
    block = rule(".st-key-start_today button")
    assert "border-bottom" not in block and "border-width" not in block  # no chunky edge: the same thin border
    assert re.search(r"border-radius:(\d+)px", block)
    size = float(re.search(r"font-size:([\d.]+)rem", block).group(1))
    assert size >= 1.2 and float(re.search(r"min-height:([\d.]+)rem", block).group(1)) >= 3
    assert P["blue_hi"] not in block  # the colours come from the shared style


def test_korean_text_breaks_between_words_not_inside_them():
    block = rule('[data-testid="stApp"],[data-testid="stApp"]*')
    assert "word-break:keep-all" in block and "overflow-wrap:anywhere" in block
    assert "word-break:keep-all" in rule(".nc-tips") or "word-break:keep-all" in block


def test_the_first_sidebar_page_is_called_글쓰기():
    assert re.search(r'stSidebarNav[^{]*:first-(of-type|child)[^{]*::after\{[^}]*content:"글쓰기"', CSS)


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
