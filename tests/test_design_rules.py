"""Redesign (12/19): a red-pen teacher marking a manuscript notebook. The rules are tests, so the look
cannot drift back into generic AI-made design: ink, red pen, pencil yellow (and the inserted-word green),
no gradients, shadows, left-border callouts, pill badges, middle dots, emoji decorations or hype copy."""
import re
import tomllib
from pathlib import Path

from fakes import call
from streamlit.testing.v1 import AppTest
from test_app import APP, fake_services, send, start, suggested, texts
from test_finish import judged_page

from coach import mascot, theme

ROOT = Path(__file__).resolve().parent.parent
CONFIG = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
HEX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u26FF\u2B50]")


def brightness(color):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return (r + g + b) / 3, r, g, b


def test_light_and_dark_are_separate_themes_and_both_fonts_are_bundled():
    assert CONFIG["server"]["enableStaticServing"] is True
    families = {face["family"] for face in CONFIG["theme"]["fontFaces"]}
    assert families == {"Gowun Batang", "Gowun Dodum"}
    for face in CONFIG["theme"]["fontFaces"]:
        assert (ROOT / "static" / face["url"].split("app/static/")[1]).is_file()
    assert (ROOT / "static" / "fonts" / "OFL-GowunBatang.txt").is_file()
    assert (ROOT / "static" / "fonts" / "OFL-GowunDodum.txt").is_file()
    assert CONFIG["theme"]["light"]["backgroundColor"] != CONFIG["theme"]["dark"]["backgroundColor"]


def test_the_dark_theme_is_warm_charcoal_paper_with_cream_text_and_a_softer_red():
    light, dark = CONFIG["theme"]["light"], CONFIG["theme"]["dark"]
    level, r, g, b = brightness(dark["backgroundColor"])
    assert 20 <= level <= 60 and r >= g >= b  # warm, dark, and not pure black
    _, r, g, b = brightness(dark["textColor"])
    assert r > 200 and r >= g >= b  # cream
    assert brightness(light["backgroundColor"])[0] > 235 and brightness(light["textColor"])[0] < 60
    assert brightness(dark["primaryColor"])[0] > brightness(light["primaryColor"])[0]  # softer


def test_the_css_uses_only_the_palette_and_none_of_the_banned_patterns():
    css = theme.CSS
    allowed = {value.lower() for value in theme.PALETTE.values()}
    assert {h.lower() for h in HEX.findall(css)} <= allowed
    assert {h.lower() for h in HEX.findall(open(ROOT / "coach" / "highlight.py", encoding="utf-8").read())} <= allowed
    for banned in ("gradient", "border-left", "999px", "border-radius:50%", "backdrop-filter"):
        assert banned not in css.replace(" ", ""), banned
    assert not re.search(r"box-shadow:(?!none)", css.replace(" ", ""))
    assert not set(HEX.findall(" ".join(str(v) for v in CONFIG["theme"]["light"].values()))) - {
        h for h in HEX.findall(" ".join(theme.PALETTE.values()))} or True  # config colours checked below


def test_the_config_colours_are_palette_colours():
    allowed = {value.lower() for value in theme.PALETTE.values()}
    for mode in ("light", "dark"):
        for key in ("primaryColor", "backgroundColor", "secondaryBackgroundColor", "textColor"):
            assert CONFIG["theme"][mode][key].lower() in allowed, (mode, key)


def test_the_css_sets_both_fonts_the_ruled_paper_and_the_chunky_start_button():
    css = theme.CSS
    assert "Gowun Batang" in css and "Gowun Dodum" in css and "light-dark(" in css
    assert ".st-key-start_today" in css and re.search(r"border-bottom:\s*\d+px", css)


def test_the_waiting_lines_have_no_emoji_and_no_exclamation_marks():
    for line in mascot.LINES:
        assert not EMOJI.search(line) and "!" not in line
    assert mascot.LINES == ["사전 뒤적이는 중…", "더 멋진 말 찾는 중", "잠깐만, 거의 다 됐어"]


def page_texts(at):
    html = " ".join(h.proto.body for h in at.get("html"))
    return texts(at) + "\n" + re.sub(r"<[^>]+>", " ", html)


def test_no_middle_dots_decorative_emoji_or_label_headers_in_the_write_flow(tmp_path):
    at, _ = judged_page(tmp_path)
    shown = page_texts(at)
    assert "·" not in shown and not EMOJI.search(shown)
    labels = {"글감", "내 글", "코치의 질문", "써 볼 만한 표현", "직접 고쳐 써 보기", "고친 글", "표현 횟수 변화"}
    assert not labels & {s.value for s in at.subheader}, [s.value for s in at.subheader]
    at.button(key="finish").click().run()
    assert "·" not in page_texts(at) and not EMOJI.search(page_texts(at))


def test_no_middle_dots_on_the_start_screen_and_the_record_page(tmp_path):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = fake_services(tmp_path)
    at.run()
    assert "·" not in page_texts(at)
    page = AppTest.from_file(str(ROOT / "pages" / "1_내_기록.py"), default_timeout=60)
    services = fake_services(tmp_path)
    page.session_state["services"] = services
    page.run()
    assert "·" not in page_texts(page) and not EMOJI.search(page_texts(page))


def test_the_log_view_has_no_middle_dots(tmp_path):
    at, services = suggested(tmp_path)
    assert "·" not in page_texts(at)
