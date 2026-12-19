"""12/20: a slang card with no dictionary suggestion (e.g. 개꿀) gets one more line under its question, telling me to
put the thing into my own words. A card that has a suggestion does not get it."""
from fakes import call
from test_app import fake_services, send, start

LINE = "이 말 대신 무엇이 어땠는지 내 말로 풀어 써 보세요."
DRAFT = "진짜 너무 피곤했다. 밥은 개꿀이었다."


def page(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="그때 어떤 마음이었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 너무 피곤했다"}]))
    at = send(start(services), DRAFT)
    at.button(key="suggest").click().run()
    assert not at.exception
    return at


def test_the_slang_card_without_a_suggestion_has_the_line_right_under_its_question(tmp_path):
    at = page(tmp_path)
    captions = [c.value for c in at.caption]
    assert captions.count(LINE) == 1
    question = captions.index("어떤 점이 그렇게 느껴졌어요?")
    assert captions[question + 1] == LINE


def test_a_card_with_a_suggestion_does_not_get_it(tmp_path):
    at = page(tmp_path)
    notes = [m.value for m in at.markdown if m.value.startswith("①")]
    assert notes and LINE not in notes[0]
    assert [c.value for c in at.caption].count(LINE) == 1  # only the one slang card
