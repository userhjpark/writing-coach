"""내 코치: a small original mascot shown while the model works (user-testing feedback, item 6)."""
import re

from coach import mascot

LINES = ["사전 뒤적이는 중… 📖", "더 멋진 말 찾는 중!", "잠깐만, 거의 다 됐어!"]


def test_the_mascot_is_a_pencil_named_내_코치_with_a_face_and_my_three_waiting_lines():
    html = mascot.mascot_html()
    assert "내 코치" in html and "<svg" in html
    assert all(line in html for line in LINES)
    assert html.count("<circle") >= 4  # two eyes and two cheeks
    assert "<path" in html  # the smile


def test_the_waiting_lines_are_exactly_the_ones_i_chose():
    assert mascot.LINES == LINES


def test_it_is_light_and_self_contained():
    html = mascot.mascot_html()
    assert len(html) < 6000
    assert "<script" not in html and "http" not in html and "url(" not in html
    assert "@keyframes" in html and "prefers-reduced-motion" in html  # gentle, and can be switched off
    assert not re.search(r"\bon\w+=", html)  # no inline handlers


def test_the_animation_is_pure_css_so_the_server_does_nothing_while_waiting(monkeypatch):
    shown = []

    class Holder:
        def html(self, body):
            shown.append(("html", body))

        def empty(self):
            shown.append(("empty", None))

    class FakeStreamlit:
        def empty(self):
            return Holder()

    monkeypatch.setattr(mascot, "st", FakeStreamlit())
    with mascot.waiting():
        assert [kind for kind, _ in shown] == ["html"]
    assert [kind for kind, _ in shown] == ["html", "empty"]  # gone as soon as the work is done


def test_it_is_removed_even_if_the_work_fails(monkeypatch):
    calls = []

    class Holder:
        html = lambda self, body: calls.append("html")  # noqa: E731
        empty = lambda self: calls.append("empty")  # noqa: E731

    monkeypatch.setattr(mascot, "st", type("S", (), {"empty": lambda self: Holder()})())
    try:
        with mascot.waiting():
            raise RuntimeError("model failed")
    except RuntimeError:
        pass
    assert calls == ["html", "empty"]
