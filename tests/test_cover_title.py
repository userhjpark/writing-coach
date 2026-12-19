"""12/19: the start screen's title matches the presentation cover: "WRITING COACH" large and bold in a strong display font
(Archivo Black, SIL Open Font License, shipped as WOFF2 in static/fonts), and under it, smaller, "생각을 깊게 하는
글쓰기 표현 코치". The old kicker line is gone. The writing page keeps its own title."""
import re
import tomllib
from pathlib import Path

from streamlit.testing.v1 import AppTest
from test_app import APP, fake_services
from test_design_feedback import rule, walk

from coach import theme

ROOT = Path(__file__).resolve().parent.parent
TITLE = "WRITING COACH"
SUBTITLE = "생각을 깊게 하는 글쓰기 표현 코치"


def start_screen(tmp_path):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = fake_services(tmp_path)
    at.run()
    assert not at.exception
    return at


def test_the_main_title_is_writing_coach_and_the_subtitle_sits_under_it(tmp_path):
    at = start_screen(tmp_path)
    assert [t.value for t in at.title] == [TITLE]
    shown = walk(at.main, [])
    title = shown.index(TITLE)
    subtitle = next(i for i, v in enumerate(shown) if SUBTITLE in v)
    assert title < subtitle < next(i for i, v in enumerate(shown) if "안녕!" in v)


def test_the_old_kicker_line_is_gone(tmp_path):
    at = start_screen(tmp_path)
    assert "nc-kicker" not in theme.CSS
    assert not any(m.proto.body.strip() == '<div class="nc-kicker">생각을 깊게 하는</div>' for m in at.markdown)
    assert not [v for v in walk(at.main, []) if v.strip() == "생각을 깊게 하는"]


def test_the_title_is_large_bold_and_in_the_display_font():
    title = rule(".st-key-title_block h1")
    assert float(re.search(r"font-size:([\d.]+)rem", title).group(1)) >= 3.0
    assert "Archivo Black" in title or "var(--display)" in title
    assert "'Archivo Black'" in theme.CSS


def test_the_display_font_reaches_the_text_inside_the_heading():
    # found live: the global "every element in the app uses the UI font" rule also hits the elements inside the h1,
    # so the font on the h1 alone never reached the letters (Chrome drew the title in Gowun Dodum)
    css = theme.CSS.replace(" ", "").replace("\n", "")
    assert re.search(r"\.st-key-title_blockh1\*\{font-family:var\(--display\)!important\}", css)


def test_the_subtitle_is_smaller_than_the_title_and_readable():
    sub = rule(".nc-subtitle")
    size = float(re.search(r"font-size:([\d.]+)rem", sub).group(1))
    assert 1.0 <= size <= 1.5 and "color:var(--fg)" in sub
    assert size < float(re.search(r"font-size:([\d.]+)rem", rule(".st-key-title_block h1")).group(1))


def test_the_title_font_is_registered_and_shipped_with_its_licence():
    faces = tomllib.loads((ROOT / ".streamlit/config.toml").read_text(encoding="utf-8"))["theme"]["fontFaces"]
    face = next(f for f in faces if f["family"] == "Archivo Black")
    path = ROOT / face["url"].replace("app/static", "static")
    assert path.exists() and path.stat().st_size > 10_000
    # Streamlit writes format("woff2") for every registered font: a TTF is silently ignored and the title falls back
    assert path.suffix == ".woff2" and path.read_bytes()[:4] == b"wOF2"
    licence = (ROOT / "static/fonts/OFL-ArchivoBlack.txt").read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE Version 1.1" in licence and "Archivo Black" in licence
    assert "Archivo Black" in (ROOT / "static/fonts/README.txt").read_text(encoding="utf-8")


def test_the_writing_page_keeps_its_own_title(tmp_path):
    at = start_screen(tmp_path)
    at.button(key="start_today").click().run()
    assert [t.value for t in at.title] == ["글쓰기 표현 코치"]
