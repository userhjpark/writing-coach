"""Design feedback 12/19 (after seeing the redesign in the browser): two fonts only, plain sheets with a thin
ink border, the agent's first decision above the question, no Deploy button, tips beside the mascot,
and strong contrast for everything I read."""
import re
import tomllib
from pathlib import Path

from fakes import call
from test_app import fake_services, send, start, texts

from coach import mascot, theme
from coach.highlight import edit_view, highlight

ROOT = Path(__file__).resolve().parent.parent
CONFIG = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
CSS = theme.CSS.replace(" ", "")
TIPS = [
    "팁: '너무' 대신 얼마나 그랬는지 장면으로 보여 주기!",
    "팁: 한 문장엔 한 가지 생각만!",
    "팁: '슬펐다' 말고 그때 뭘 했는지 써 보기!",
    "팁: 같은 말이 세 번 나오면 하나는 바꿔 보기!",
    "팁: 다 쓰면 소리 내서 한 번 읽어 보기!",
    "팁: 마지막 문장엔 내 생각 한 줄!",
]


def rule(selector):
    """The CSS block whose selector list contains `selector`."""
    match = re.search(r"[^}]*" + re.escape(selector.replace(" ", "")) + r"[^{]*\{([^}]*)\}", CSS)
    assert match, selector
    return match.group(1)


# 1. fonts: my writing in Gowun Batang, everything else in Gowun Dodum
def test_the_theme_font_is_the_buttons_font_and_batang_is_only_for_my_writing():
    assert CONFIG["theme"]["font"] == "Gowun Dodum"
    assert "Gowun Batang" in rule("textarea") + rule("textarea")  # the draft and rewrite boxes
    outside = CSS.replace(rule("textarea"), "")
    assert outside.count("GowunBatang") <= 2  # a variable for my writing and the rules that use it
    for sample in (highlight("내 글", []), edit_view("내 글", [], [])):
        assert "Gowun Batang" in sample  # my text shown back to me
    assert "Gowun Batang" not in mascot.mascot_html() + mascot.greeting_html()
    body = rule("html,body") if "html,body" in CSS else rule("[data-testid=\"stApp\"]")
    assert "Gowun Dodum" in body or "var(--ui)" in body


# 2. sheets
def test_the_ruled_lines_are_fainter_and_each_block_sits_on_a_plain_sheet():
    assert float(re.search(r"stroke-opacity='([\d.]+)'", theme.CSS).group(1)) <= 0.1
    sheet = rule(".st-key-sheet_text")
    assert theme.PALETTE["sheet"] in sheet or "var(--sheet)" in sheet
    assert re.search(r"border:1px", sheet) and "box-shadow" not in sheet
    radius = int(re.search(r"border-radius:(\d+)px", sheet).group(1))
    assert 0 < radius <= 6
    for key in ("sheet_question", "sheet_decision", "sheet_thoughts"):
        assert f".st-key-{key}" in CSS
    assert '[data-testid="stVerticalBlockBorderWrapper"]' in CSS  # the suggestion notes are sheets too
    assert "--sheet:light-dark(#ffffff," in CSS


def walk(node, out):
    for child in getattr(node, "children", {}).values():
        if hasattr(child, "value") and not hasattr(child, "children"):
            out.append(str(child.value))
        walk(child, out)
    return out


# 3. the agent's first decision comes before the question
def test_the_first_decision_is_above_the_question_and_not_repeated_below(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무엇이 가장 힘들었나요?", reason="이유가 없다"))
    at = send(start(services))
    shown = walk(at.main, [])
    decision = next(i for i, v in enumerate(shown) if "먼저 질문하기로 했어요" in v)
    question = next(i for i, v in enumerate(shown) if v == "무엇이 가장 힘들었나요?")
    assert decision < question and "이유가 없다" in shown[decision]
    assert sum("먼저 질문하기로 했어요" in v for v in shown) == 1  # moved, not copied


def test_no_decision_sheet_before_anything_was_decided():
    assert "먼저 질문하기로 했어요" not in texts(start())


# 4. toolbar
def test_the_deploy_button_is_hidden_and_the_toolbar_is_clear():
    assert CONFIG["client"]["toolbarMode"] == "minimal"
    top = float(re.search(r"stMainBlockContainer\"\]\{[^}]*padding-top:([\d.]+)rem", CSS).group(1))
    assert top >= 3.5


# 6. tips beside the mascot
def test_the_tips_are_exactly_the_six_i_wrote():
    assert mascot.TIPS == TIPS


def test_both_mascot_screens_have_a_tip_box_in_the_same_row_that_wraps_below_on_narrow_screens():
    for html in (mascot.greeting_html(), mascot.mascot_html()):
        assert all(tip in html for tip in TIPS)
        compact = html.replace(" ", "")
        assert 'class="nc-tips"' in compact and "flex-wrap:wrap" in compact
        tip_rule = re.search(r"\.nc-tips\{([^}]*)\}", compact).group(1)
        assert "border:1px" in tip_rule and "box-shadow" not in tip_rule
        assert "@media(max-width" in compact  # narrow: the box goes below
        assert compact.count("<span>") + compact.count("<span ") >= 6 or html.count("nc-tip-item") >= 6
        assert "prefers-reduced-motion" in html


def test_only_one_tip_shows_at_a_time_and_the_bubble_is_not_dimmed_while_running():
    html = mascot.mascot_html().replace(" ", "")
    assert html.count("@keyframesnc-tip") == 1
    assert "animation-delay:" in html
    assert ".stElementContainer:has(iframe)" in CSS and "opacity:1" in rule(".stElementContainer:has(iframe)")


# 7. readability
def test_my_boxes_are_white_with_a_clear_border_bigger_text_and_padding():
    box = rule("textarea")
    assert "font-size:18px" in box.replace("1.1rem", "18px") or "font-size:18px!important" in box
    assert re.search(r"border:(1\.5|2)px", box) and "var(--sheet)" in box and "padding:" in box
    assert re.search(r"line-height:1\.[789]", box)


def test_nothing_is_dimmed_or_faint_grey():
    for value in re.findall(r"opacity:([\d.]+)", CSS):
        assert float(value) >= 0.9, value
    assert "color:gray" not in CSS and "#888" not in CSS
