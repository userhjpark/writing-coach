"""User-testing fix 5: the UI says 일상 / 어른스럽게 / 문학처럼. Internal names and data/levels.md stay (R3)."""
import json
from pathlib import Path

from fakes import call
from test_app import fake_services, send, start, texts

from coach.agent.loop import LEVEL_NAMES
from coach.situation import ui_level, ui_text

ROOT = Path(__file__).resolve().parent.parent


def test_the_ui_name_of_the_third_level_is_문학처럼_and_the_others_are_unchanged():
    assert [ui_level(x) for x in ("일상", "어른스럽게", "멋드러지게")] == ["일상", "어른스럽게", "문학처럼"]
    assert ui_level("something else") == "something else"
    assert ui_text("멋드러지게 후보를 골랐다") == "문학처럼 후보를 골랐다"


def test_internal_names_and_the_r3_level_guide_are_unchanged():
    assert LEVEL_NAMES == ["일상", "어른스럽게", "멋드러지게"]
    levels = (ROOT / "data" / "levels.md").read_text(encoding="utf-8")
    assert "### 3. 멋드러지게" in levels and "문학처럼" not in levels
    items = json.loads((ROOT / "data" / "eval" / "r3_items.json").read_text(encoding="utf-8"))["items"]
    assert any(i["level"] == "멋드러지게" for i in items)  # the R3 data still uses the internal name
    assert "문학처럼" not in (ROOT / "data" / "eval" / "r3_items.json").read_text(encoding="utf-8")


def page(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="멋드러지게 후보를 찾는다"),
        call("suggest_expressions", reason="멋드러지게 하나를 골랐다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 아무것도 하기 싫었다"}]))
    at = send(start(services))
    return at


def test_the_situation_radio_shows_the_new_name_and_keeps_the_internal_value(tmp_path):
    at = page(tmp_path)
    assert list(at.radio(key="level").options) == ["일상", "어른스럽게", "문학처럼"]
    at.radio(key="level").set_value("문학처럼").run()
    assert at.session_state["level"] == "멋드러지게"


def test_the_suggestion_and_the_coach_thoughts_say_문학처럼_not_멋드러지게(tmp_path):
    at = page(tmp_path)
    at.button(key="suggest").click().run()
    assert not at.exception
    shown = texts(at)
    assert "문학처럼" in shown and "멋드러지게" not in shown
