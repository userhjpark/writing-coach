"""내 코치: a small original mascot (user testing: the inline SVG was stripped and cut off, E2).

It is drawn inside an iframe (st.iframe) as an <img> with a data URI, so Streamlit's HTML
sanitizer cannot strip it, the frame has a fixed height so nothing is cut off, and the image
falls back to the ✏️ emoji if it cannot be drawn."""
import base64
import re

from coach import mascot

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
    assert "<svg" not in html  # no inline SVG for a sanitizer to strip
    assert '<img' in html and 'data:image/svg+xml;base64,' in html
    svg = decoded_svg(html)
    assert 'xmlns="http://www.w3.org/2000/svg"' in svg  # needed for an SVG used as an image
    assert "viewBox" in svg and 'width="' in svg and 'height="' in svg


def test_the_image_falls_back_to_the_pencil_emoji():
    assert 'alt="✏️"' in mascot.mascot_html()


def test_it_is_light_and_has_no_scripts_or_links():
    html = mascot.mascot_html()
    assert len(html) < 9000
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert len(scripts) == 1 and "frameElement" in scripts[0]  # only the one that fits the frame to its content
    assert not re.search(r"fetch|XMLHttp|parent|top\.|location|cookie|storage", scripts[0])
    assert "<script" not in html.replace("<script>", "", 1) and "http" not in html
    assert set(re.findall(r"url\(([^)]*)\)", html)) == {"/app/static/fonts/GowunDodum-Regular.woff2"}  # our own font only
    assert "@keyframes" in html and "prefers-reduced-motion" in html  # gentle, and can be switched off
    assert not re.search(r"\bon\w+=", html)


def test_the_page_is_a_whole_document_with_no_margin_and_nothing_hidden():
    html = mascot.mascot_html()
    assert html.lstrip().lower().startswith("<!doctype html>") and 'charset="utf-8"' in html.lower()
    assert "margin:0" in html.replace(" ", "")
    assert "overflow:hidden" not in html.replace(" ", "")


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
        self.calls.append(("empty", None, None))


def fake_streamlit(calls):
    class FakeStreamlit:
        def empty(self):
            return Holder(calls)

        def iframe(self, src, height=None, **kwargs):
            calls.append(("iframe", src, height))

        def html(self, body):  # the old, sanitized way must not be used
            calls.append(("html", body, None))

    return FakeStreamlit()


def test_it_is_drawn_in_a_tall_enough_frame_and_taken_away_when_the_work_is_done(monkeypatch):
    calls = []
    monkeypatch.setattr(mascot, "st", fake_streamlit(calls))
    with mascot.waiting():
        assert [c[0] for c in calls] == ["iframe"]
        assert calls[0][2] == "content"  # the frame is measured to fit pencil, bubble and tip box
        assert "내 코치" in calls[0][1]
    assert [c[0] for c in calls] == ["iframe", "empty"]


def test_it_is_removed_even_if_the_work_fails(monkeypatch):
    calls = []
    monkeypatch.setattr(mascot, "st", fake_streamlit(calls))
    try:
        with mascot.waiting():
            raise RuntimeError("model failed")
    except RuntimeError:
        pass
    assert [c[0] for c in calls] == ["iframe", "empty"]


def test_the_greeting_is_drawn_in_its_own_tall_frame(monkeypatch):
    calls = []
    monkeypatch.setattr(mascot, "st", fake_streamlit(calls))
    mascot.show_greeting()
    assert [c[0] for c in calls] == ["iframe"] and "안녕!" in calls[0][1]
    assert calls[0][2] == "content"


def test_the_page_draws_it_while_the_model_works(tmp_path):
    from pathlib import Path
    source = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    assert "coach_waiting" in source and "mascot" in source
