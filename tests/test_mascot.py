"""내 코치: a small original pencil with a face, shown while the model works and on the start screen.

Design fix 12/19: it is drawn in the page itself (st.html), not in an iframe, so the speech bubble and the tip
box inherit the very same font as the buttons (Gowun Dodum) by construction, with no second font to load, no
frame to size and no opaque backdrop. The pencil is an <img> with a data URI (an inline SVG is stripped by the
sanitizer), with the pencil emoji as its fallback. The CSS lives in coach/mascot.py and is part of the page CSS."""
import base64
import re

from coach import mascot, theme

LINES = ["사전 뒤적이는 중…", "더 멋진 말 찾는 중", "잠깐만, 거의 다 됐어"]  # no emoji or ! (redesign)


def decoded_svg(html):
    uri = re.search(r'src="data:image/svg\+xml;base64,([^"]+)"', html).group(1)
    return base64.b64decode(uri).decode("utf-8")


def test_the_mascot_is_a_pencil_named_내_코치_with_a_face_and_my_three_waiting_lines():
    html = mascot.mascot_html()
    assert "내 코치" in html and all(line in html for line in LINES)
    svg = decoded_svg(html)
    assert svg.count("<circle") >= 4  # two eyes and two cheeks
    assert "<path" in svg  # the smile


def test_the_waiting_lines_are_exactly_the_ones_i_chose():
    assert mascot.LINES == LINES


def test_the_svg_is_an_image_not_inline_markup_so_it_survives_sanitizing():
    html = mascot.mascot_html()
    assert "<svg" not in html
    assert '<img' in html and 'data:image/svg+xml;base64,' in html
    svg = decoded_svg(html)
    assert 'xmlns="http://www.w3.org/2000/svg"' in svg and "viewBox" in svg and 'width="' in svg and 'height="' in svg


def test_the_image_falls_back_to_the_pencil_emoji():
    assert 'alt="✏️"' in mascot.mascot_html()


def test_the_markup_is_a_light_fragment_with_no_scripts_links_styles_or_font_of_its_own():
    for html in (mascot.mascot_html(), mascot.greeting_html()):
        assert len(html) < 6000
        assert not re.search(r"<script|<style|<iframe|<html|<link|http|url\(|@font-face|font-family", html, re.I)
        assert not re.search(r"\bon\w+=", html)


def test_the_css_is_part_of_the_page_css_and_sets_no_font_so_the_buttons_font_is_inherited():
    css = mascot.MASCOT_CSS
    assert css in theme.CSS
    assert "font-family" not in css and "@font-face" not in css
    assert "@keyframes" in css and "prefers-reduced-motion" in css  # gentle, and can be switched off
    assert "word-break:keep-all" in css.replace(" ", "") or "word-break:keep-all" in theme.CSS.replace(" ", "")
    assert "http" not in css and "url(" not in css


def test_the_greeting_says_안녕_with_the_pencil():
    html = mascot.greeting_html()
    assert "안녕! 오늘도 세 문장만 써 볼까?" in html and "data:image/svg+xml;base64," in html and 'alt="✏️"' in html


class Holder:
    def __init__(self, calls):
        self.calls = calls

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def empty(self):
        self.calls.append(("empty", None))


def fake_streamlit(calls):
    class FakeStreamlit:
        def empty(self):
            return Holder(calls)

        def html(self, body, **kwargs):
            calls.append(("html", body))

        def iframe(self, *args, **kwargs):  # an iframe must not be used any more
            calls.append(("iframe", None))

    return FakeStreamlit()


def test_it_is_drawn_inline_while_waiting_and_taken_away_when_the_work_is_done(monkeypatch):
    calls = []
    monkeypatch.setattr(mascot, "st", fake_streamlit(calls))
    with mascot.waiting():
        assert [c[0] for c in calls] == ["html"] and "내 코치" in calls[0][1]
    assert [c[0] for c in calls] == ["html", "empty"]


def test_it_is_removed_even_if_the_work_fails(monkeypatch):
    calls = []
    monkeypatch.setattr(mascot, "st", fake_streamlit(calls))
    try:
        with mascot.waiting():
            raise RuntimeError("model failed")
    except RuntimeError:
        pass
    assert [c[0] for c in calls] == ["html", "empty"]


def test_the_greeting_is_drawn_inline_too(monkeypatch):
    calls = []
    monkeypatch.setattr(mascot, "st", fake_streamlit(calls))
    mascot.show_greeting()
    assert [c[0] for c in calls] == ["html"] and "안녕!" in calls[0][1]
